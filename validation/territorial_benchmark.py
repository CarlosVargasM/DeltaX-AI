"""Held-out comparison of the forecasting models on the published series of the DeltaX-MRV master territories.

Each fold hides consecutive months at the end of a series without gaps. A territory whose series is too short is
listed with the reason; no month is filled. Two independent environments write partial files, joined with --join.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from integrations.territorial import UNITS, monthly_series, territories
from models.forecasting.run import month_index
from validation.forecast_benchmark import compare


def last_complete_run(rows):
    """Longest stretch without gaps that ends at the most recent month."""
    kept = [rows[-1]]
    for row in reversed(rows[:-1]):
        if month_index(row['month']) != month_index(kept[0]['month']) - 1:
            break
        kept.insert(0, row)
    return kept


def benchmark(identifiers, variable, models, horizon, folds, min_train, reader=monthly_series):
    evaluated, excluded = {}, {}
    for ident in identifiers:
        rows, meta = reader(ident, variable)
        rows = last_complete_run(rows)
        values = [float(r['value']) for r in rows]
        usable = [f for f in range(folds) if len(values) - horizon * (f + 1) >= min_train]
        if not usable:
            excluded[ident] = f'{len(values)} consecutive months; {min_train + horizon} required'
            continue
        cases = []
        for f in usable:
            part = values[:len(values) - horizon * f]
            cases.append({'test_period': [rows[len(part) - horizon]['month'], rows[len(part) - 1]['month']],
                          'train_months': len(part) - horizon,
                          'minimum_coverage_pct': min((r['coverage_pct'] for r in rows[:len(part)] if r.get('coverage_pct') is not None), default=None),
                          'results': compare(part, horizon, rows[0]['month'], models)})
        evaluated[ident] = {'source': meta['source'], 'geometry_sha256': meta['geometry_sha256'], 'folds': cases}
    return {'variable': variable, 'unit': UNITS[variable], 'horizon_months': horizon, 'folds': folds,
            'min_train_months': min_train, 'territories': evaluated, 'excluded': excluded}


def join(parts):
    first = parts[0]
    for part in parts[1:]:
        if part['excluded'] != first['excluded'] or part['territories'].keys() != first['territories'].keys():
            raise ValueError('The partial files do not describe the same series')
        for ident, record in part['territories'].items():
            for mine, other in zip(first['territories'][ident]['folds'], record['folds'], strict=True):
                if mine['test_period'] != other['test_period']:
                    raise ValueError('The partial files do not hide the same months')
                mine['results'].update(other['results'])
    return first


def summary(data):
    """Mean error of each model and how often it improves on repeating the same month of the previous year."""
    cases = [c['results'] for t in data['territories'].values() for c in t['folds']]
    result = {}
    for name in sorted({n for c in cases for n in c}):
        done = [c for c in cases if c.get(name, {}).get('status') == 'executed']
        entry = {'executed': len(done), 'cases': len(cases)}
        if done:
            entry['mean_mae'] = sum(c[name]['mae'] for c in done) / len(done)
            entry['mean_bias'] = sum(c[name]['bias'] for c in done) / len(done)
            entry['better_than_seasonal_naive'] = sum(c[name]['mae'] < c['seasonal_naive']['mae'] for c in done)
            cover = [c[name]['interval_80_coverage'] for c in done if 'interval_80_coverage' in c[name]]
            if cover:
                entry['interval_80_coverage'] = sum(cover) / len(cover)
        result[name] = entry
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', required=True)
    p.add_argument('--join', nargs='+', help='Partial files to join instead of running models')
    p.add_argument('--territories', nargs='+', default=['all'])
    p.add_argument('--variable', default='ndvi_mean', choices=list(UNITS))
    p.add_argument('--models', nargs='+')
    p.add_argument('--horizon', type=int, default=6)
    p.add_argument('--folds', type=int, default=3)
    p.add_argument('--min-train', type=int, default=24)
    a = p.parse_args()
    if a.join:
        data = join([json.loads(Path(f).read_text(encoding='utf-8')) for f in a.join])
        failed = {n: s for n, s in summary(data).items() if s['executed'] != s['cases']}
        data = {'generated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'summary': summary(data), **data}
    else:
        ids = territories() if a.territories == ['all'] else a.territories
        data, failed = benchmark(ids, a.variable, a.models, a.horizon, a.folds, a.min_train), {}
    if not data['territories']:
        raise SystemExit('No territory has enough consecutive months: ' + json.dumps(data['excluded']))
    Path(a.output).write_text(json.dumps(data, indent=1, allow_nan=False) + '\n', encoding='utf-8')
    if failed:
        raise SystemExit('Incomplete models: ' + json.dumps(failed))
