"""Reproducible held-out benchmark; no duplication of upstream MRV series."""
import csv
import json
import math
from pathlib import Path
from datetime import date
from importlib.metadata import version
from models.forecasting.baselines import persistence, seasonal_naive, metrics
from models.forecasting.external import timesfm_forecast, chronos_forecast, chronos3_forecast
from models.forecasting.moirai import moirai_forecast
from models.forecasting.lag_llama import lag_llama_forecast



def load_months(path, indicator, start, end):
    with open(path, newline='', encoding='utf-8') as handle:
        rows = sorted((r for r in csv.DictReader(handle) if r['indicator'] == indicator and start <= r['month'] <= end), key=lambda r:r['month'])
    a, b = date.fromisoformat(start+'-01'), date.fromisoformat(end+'-01')
    expected = (b.year-a.year)*12+b.month-a.month+1
    keys = [date.fromisoformat(r['month']+'-01') for r in rows]
    if len(rows) != expected or len(set(keys)) != expected or not keys or keys[0] != a or keys[-1] != b:
        raise ValueError('monthly series is not complete or contains duplicates')
    if any(r['status'] != 'complete' or not r['area_weighted_mean'] for r in rows):
        raise ValueError('incomplete observations; no synthetic imputation performed')
    values = [float(r['area_weighted_mean']) for r in rows]
    if not all(math.isfinite(v) for v in values):
        raise ValueError('nonfinite observations')
    return rows, values


def compare(values, horizon, first_month, model_names=None, local_files_only=False):
    """Score each model on the last months, which it never sees."""
    train, actual = values[:-horizon], values[-horizon:]
    methods = {'persistence': lambda x,h: {'point':persistence(x,h)},
               'seasonal_naive': lambda x,h: {'point':seasonal_naive(x,h)},
               'TimesFM 2.5':lambda x,h: timesfm_forecast(x,h,local_files_only=local_files_only),
               'Chronos T5 small':lambda x,h: chronos_forecast(x,h,local_files_only=local_files_only),
               'Chronos 3 tiny':lambda x,h: chronos3_forecast(x,h,local_files_only=local_files_only),
               'Moirai 2.0 small':lambda x,h: moirai_forecast(x,h,start=first_month,local_files_only=local_files_only),
               'Lag-Llama':lambda x,h: lag_llama_forecast(x,h,start=first_month,local_files_only=local_files_only)}
    selected = list(methods) if model_names is None else model_names
    results = {}
    for name in selected:
        try:
            forecast = methods[name](train,horizon)
            point = forecast['point']
            if len(point)!=horizon or not all(math.isfinite(v) for v in point): raise ValueError('invalid output')
            results[name] = {'status':'executed', **metrics(actual,point), **{k:v for k,v in forecast.items() if k not in {'point','quantiles'}}}
            if 'quantiles' in forecast:
                q=forecast['quantiles']; levels=forecast['levels']
                if len(q)!=horizon or any(len(row)!=len(levels) or not all(math.isfinite(v) for v in row) or any(a>b for a,b in zip(row,row[1:])) for row in q): raise ValueError('invalid quantile output')
                low,high=levels.index(0.1),levels.index(0.9)
                results[name]['interval_80_coverage']=sum(row[low]<=v<=row[high] for row,v in zip(q,actual))/horizon
        except Exception as exc:
            results[name] = {'status':'failed','error_type':type(exc).__name__,'error':str(exc)[:500]}
        print(name, results[name], flush=True)
    return results


def evaluate(path, model_names=None, *, indicator, start, end, horizon, source, unit, local_files_only=False):
    rows, values = load_months(path, indicator, start, end)
    if not isinstance(horizon,int) or not 0<horizon<len(values):
        raise ValueError('invalid holdout horizon')
    results = compare(values, horizon, rows[0]['month'], model_names, local_files_only)
    actual = values[-horizon:]; train = values[:-horizon]
    return {'source_url':source,'indicator':indicator,'unit':unit,'series_note':'Holdout validation; source provenance and scientific validity must be assessed independently.', 'train_months':len(train),'holdout_months':len(actual),'train_period':[rows[0]['month'],rows[-horizon-1]['month']], 'test_period':[rows[-horizon]['month'],rows[-1]['month']], 'minimum_area_coverage_train':min(float(r['area_coverage_fraction']) for r in rows[:-horizon]), 'minimum_area_coverage_test':min(float(r['area_coverage_fraction']) for r in rows[-horizon:]), 'results':results}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('csv');p.add_argument('--output',required=True);p.add_argument('--models',nargs='+');p.add_argument('--local-files-only',action='store_true');p.add_argument('--indicator',required=True);p.add_argument('--start',required=True);p.add_argument('--end',required=True);p.add_argument('--horizon',required=True,type=int);p.add_argument('--source',required=True);p.add_argument('--unit',required=True);args=p.parse_args()
    out=evaluate(args.csv,args.models,indicator=args.indicator,start=args.start,end=args.end,horizon=args.horizon,source=args.source,unit=args.unit,local_files_only=args.local_files_only)
    Path(args.output).write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
