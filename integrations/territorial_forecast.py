"""Forecast of the next months for every territory of the master, with the models already compared on them.

A territory needs the same minimum of consecutive months as the comparison. The expected error of
each model is the one measured on months it had not seen (validation/forecast_territories.json).
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from integrations.territorial import UNITS, monthly_series, territories
from models.forecasting.run import month_index, month_label, run
from validation.territorial_benchmark import last_complete_run

MODELS = ('seasonal_naive', 'Chronos 3 tiny', 'TimesFM 2.5')


def forecast(identifiers, variable, horizon, min_train, models=MODELS, reader=monthly_series):
    done, excluded = {}, {}
    for ident in identifiers:
        rows, meta = reader(ident, variable)
        rows = last_complete_run(rows)
        if len(rows) < min_train:
            excluded[ident] = f'{len(rows)} consecutive months; {min_train} required'
            continue
        last = month_index(rows[-1]['month'])
        result = run(rows, territory=ident, source=meta['source'], variable=variable, unit=meta['unit'], models=models,
                     start=month_label(last + 1) + '-01', end=month_label(last + horizon) + '-01')
        failed = {n: r['error'] for n, r in result['results'].items() if r['status'] != 'executed'}
        if failed:
            raise RuntimeError(f'{ident}: {failed}')
        done[ident] = {'geometry_sha256': meta['geometry_sha256'], 'history': [[r['month'], r['value']] for r in rows],
                       'forecast': {n: r['monthly'] for n, r in result['results'].items()}}
    return {'schema': 'deltax.territorial-forecast/1', 'generated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'kind': 'forecast', 'variable': variable, 'unit': UNITS[variable], 'horizon_months': horizon,
            'territories': done, 'excluded': excluded}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--territories', nargs='+', default=['all'])
    p.add_argument('--variable', default='ndvi_mean', choices=list(UNITS))
    p.add_argument('--models', nargs='+', default=list(MODELS))
    p.add_argument('--horizon', type=int, default=6)
    p.add_argument('--min-train', type=int, default=24)
    a = p.parse_args()
    data = forecast(territories() if a.territories == ['all'] else a.territories, a.variable, a.horizon, a.min_train, a.models)
    if not data['territories']:
        raise SystemExit('No territory has enough consecutive months')
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(data, indent=1, allow_nan=False) + '\n', encoding='utf-8')
    print(len(data['territories']), 'territories forecast;', len(data['excluded']), 'excluded')
