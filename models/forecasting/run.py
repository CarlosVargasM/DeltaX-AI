"""Forecast a user-supplied regular monthly series; no fixed territory or source."""
import argparse
import csv
import json
import math
from importlib import import_module
from pathlib import Path
from datetime import date
from integrations.series_sources import retrieve
from models.forecasting.baselines import persistence, seasonal_naive
from models.forecasting.external import timesfm_forecast, chronos_forecast, chronos3_forecast
from models.forecasting.moirai import moirai_forecast
from models.forecasting.lag_llama import lag_llama_forecast

def month_index(s):
    d = date.fromisoformat(s[:7] + '-01')
    return d.year * 12 + d.month - 1

def month_label(i):
    return f'{i//12:04d}-{i%12+1:02d}'

def run(rows, *, territory, source, variable, unit, start, end, models=None,
        date_column='month', value_column='value', filters=None, additive=False, adapters=None):
    filters = filters or {}
    series = sorted((month_index(r[date_column]), float(r[value_column]))
                    for r in rows if all(r.get(k)==v for k,v in filters.items()))
    if not series or not all(math.isfinite(v) for _,v in series):
        raise ValueError('Missing or nonfinite observations')
    keys, values = zip(*series)
    if list(keys) != list(range(keys[0], keys[-1]+1)):
        raise ValueError('Monthly series contains gaps or duplicate dates')
    first, last = month_index(start), month_index(end)
    if first <= keys[-1] or last < first:
        raise ValueError('Forecast dates must follow observations')
    horizon = last - keys[-1]
    offset = first - keys[-1] - 1
    methods = {
        'persistence': lambda: {'point': persistence(list(values), horizon)},
        'seasonal_naive': lambda: {'point': seasonal_naive(list(values), horizon)},
        'TimesFM 2.5': lambda: timesfm_forecast(list(values), horizon),
        'Chronos T5 small': lambda: chronos_forecast(list(values), horizon),
        'Chronos 3 tiny': lambda: chronos3_forecast(list(values), horizon),
        'Moirai 2.0 small': lambda: moirai_forecast(list(values), horizon,start=month_label(keys[0])),
        'Lag-Llama': lambda: lag_llama_forecast(list(values), horizon,start=month_label(keys[0])),
    }
    def invoke_adapter(spec):
        module, name = spec['callable'].split(':',1)
        fn = getattr(import_module(module),name)
        return fn(list(values),horizon,**spec.get('kwargs',{}))
    for name,spec in (adapters or {}).items():
        methods[name] = lambda spec=spec: invoke_adapter(spec)
    results = {}
    for name in models if models is not None else methods:
        try:
            output = methods[name]()
            point = [float(v) for v in output['point']]
            if len(point)!=horizon or not all(math.isfinite(v) for v in point):
                raise ValueError('Invalid forecast output')
            selected = point[offset:]
            result = {'status':'executed','monthly':dict(zip(map(month_label,range(first,last+1)),selected))}
            if additive:
                result['period_total'] = sum(selected)
            results[name] = result
        except Exception as exc:
            results[name] = {'status':'failed','error':str(exc)}
    return {'territory':territory,'source':source,'variable':variable,'unit':unit,
            'history':[month_label(keys[0]),month_label(keys[-1])],
            'forecast':[start,end],'filters':filters,'results':results}

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('csv',help='Local CSV or HTTPS URL; use - for configured sources')
    p.add_argument('config',help='JSON keyword arguments for run')
    p.add_argument('--output',required=True)
    a=p.parse_args()
    config=json.loads(Path(a.config).read_text(encoding='utf-8'))
    sources=config.pop('sources',[])
    if a.csv != '-':
        sources.insert(0,a.csv)
    columns=[config.get('date_column','month'),config.get('value_column','value'),*(config.get('filters') or {})]
    def validate(rows):
        run(rows,**{**config,'source':'validation','models':[]})
    rows, provenance=retrieve(sources,columns,validator=validate)
    config['source']=provenance['source']
    result=run(rows,**config)
    result['provenance']=provenance
    Path(a.output).write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
