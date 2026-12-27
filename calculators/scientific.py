"""Calculators backed by native scientific engines, not substitute formulas.

The public query uses only the inputs needed by its model. Data preparation is
a service concern: a provider resolves model-native inputs and records their
provenance. Original examples and local/territorial runs are separate modes.
No silent model, input, unit or data substitution.
"""
import argparse
import json
import math
from datetime import date
from pathlib import Path
from statistics import mean
from types import SimpleNamespace

FORECAST_MODELS = ('TimesFM 2.5', 'Chronos T5 small', 'Chronos 3 tiny',
                   'Moirai 2.0 small', 'Lag-Llama')
PROCESS_MODELS = ('AquaCrop-OSPy', 'RothC_Py', 'Banana-N', 'DSSAT', 'SIMPLE')
CARBON_MODELS = ('ICBM', 'InVEST', 'Yasso')
NUTRIENT_MODELS = ('QUEFTS',)
NATIVE_EXPANSION = ('CBM-CFS3','CLIMADA','Oasis LMF','3-PG','MINIP')
ROOT = Path(__file__).resolve().parents[1]


def finite(value, *, positive=False):
    if isinstance(value, bool):
        raise ValueError('Invalid number')
    value = float(value)
    if not math.isfinite(value) or (positive and value <= 0):
        raise ValueError('Invalid number')
    return value


def result(metric, value, unit):
    return {'metric': metric, 'value': finite(value), 'unit': unit}


def _predict(model, values, horizon, start, freq, local_files_only=False):
    from models.forecasting.external import timesfm_forecast, chronos_forecast, chronos3_forecast
    from models.forecasting.moirai import moirai_forecast
    from models.forecasting.lag_llama import lag_llama_forecast
    fn = {'TimesFM 2.5': timesfm_forecast, 'Chronos T5 small': chronos_forecast,
          'Chronos 3 tiny': chronos3_forecast, 'Moirai 2.0 small': moirai_forecast,
          'Lag-Llama': lag_llama_forecast}[model]
    kwargs = {'local_files_only': local_files_only}
    if model in ('Moirai 2.0 small', 'Lag-Llama'):
        kwargs.update(start=start, freq=freq)
    output = fn(values, horizon, **kwargs)
    if len(output['point']) != horizon:
        raise ValueError('Incomplete native prediction')
    output['point'] = [finite(x) for x in output['point']]
    return output


def production(model, area_ha, crop, location, *, sources=None, year=None,
               local_files_only=False):
    """New native inference, using the shared FAOSTAT production/area history."""
    from integrations.agricultural import SharedSources
    area = finite(area_ha, positive=True)
    record = (sources or SharedSources()).crop_record(crop, location)
    years = sorted(record['annual'])
    latest = years[-1]
    target = int(year if year is not None else date.today().year + 1)
    if target <= latest:
        raise ValueError('Forecast year must follow available observations')
    first = len(years) - 1
    while first and years[first] - years[first-1] == 1:
        first -= 1
    values = [record['annual'][y]['yield_t_ha'] for y in years[first:]]
    native = _predict(model, values, target - latest, str(years[first]), 'Y',
                      local_files_only)
    rate = native['point'][-1]
    if rate < 0:
        raise ValueError('Native model predicted a negative yield; no clipping applied')
    return result(f'Producción pronosticada, referencia nacional · {target}', area * rate, 't'), {
        'model': model, 'native': native, 'crop': record['name'], 'country': record['country'],
        'source': record['source'], 'source_sha256': record['source_sha256'],
        'history': [years[first], latest], 'area_ha': area, 'target_year': target,
        'scope': 'National yield reference, not a farm-specific yield measurement'}


def territorial_forecast(model, territory, variable, target_month, *, sources=None,
                         local_files_only=False):
    """New native inference with the shared EarthEngine territorial master."""
    from integrations.territorial import monthly_series
    from models.forecasting.run import month_index
    from validation.territorial_benchmark import last_complete_run
    loader = (lambda name: sources.raw(sources.stock + name)) if sources is not None else None
    rows, metadata = monthly_series(territory, variable, loader=loader)
    rows = last_complete_run(rows)
    horizon = month_index(target_month) - month_index(rows[-1]['month'])
    if horizon < 1:
        raise ValueError('Forecast month must be later than the last complete month')
    native = _predict(model, [r['value'] for r in rows], horizon, rows[0]['month'], 'M',
                      local_files_only)
    return result(f'{variable} pronosticado · {target_month}', native['point'][-1], metadata['unit']), {
        'model': model, 'native': native, 'history': [rows[0]['month'], rows[-1]['month']],
        'scope': 'A stock forecast is not gross capture or certified removal', **metadata}


def forecast_reference(model, territory, *, sources=None, fold=0, benchmark=None,
                       local_files_only=False):
    """Re-execute a previously published DeltaX held-out case, not upstream training."""
    from integrations.territorial import monthly_series
    from validation.territorial_benchmark import last_complete_run
    from models.forecasting.baselines import metrics
    benchmark = benchmark or json.loads((ROOT/'validation/forecast_territories.json').read_text())
    case = benchmark['territories'][territory]['folds'][fold]
    end = case['test_period'][-1]
    loader = (lambda name: sources.raw(sources.stock + name)) if sources is not None else None
    rows, metadata = monthly_series(territory, benchmark['variable'], loader=loader)
    rows = last_complete_run([r for r in rows if r['month'] <= end])
    n = benchmark['horizon_months']
    v = [r['value'] for r in rows]
    if len(v)-n != case['train_months'] or rows[-n]['month'] != case['test_period'][0] or rows[-1]['month'] != end:
        raise ValueError('Shared history no longer matches the original benchmark period')
    if metadata['geometry_sha256'] != benchmark['territories'][territory]['geometry_sha256']:
        raise ValueError('Territory geometry changed since the prior benchmark')
    native = _predict(model, v[:-n], n, rows[0]['month'], 'M', local_files_only)
    score = metrics(v[-n:], native['point'])
    expected = case['results'][model]
    comparison = {k: {'expected': expected[k], 'actual': score[k],
                     'absolute_difference': abs(expected[k]-score[k])}
                  for k in ('mae', 'rmse', 'bias')}
    return result('Error absoluto medio · prueba previa reproducida', score['mae'], benchmark['unit']), {
        'model': model, 'native': native, 'comparison': comparison,
        'test_period': case['test_period'], 'train_months': case['train_months'], **metadata}


def reference(model, *, upstream=None):
    """Execute the existing scientific reproduction using original model inputs."""
    if model == 'SIMPLE':
        from models.agriculture.simple import compare_reference
        if upstream is None:
            raise ValueError('Pinned SIMPLE checkout required')
        return compare_reference(upstream)
    from validation.scientific_benchmark import run
    return run(model, SimpleNamespace(rothc_dir=upstream, banana_dir=upstream))


def _reference_value(model, output):
    if model == 'AquaCrop-OSPy':
        return result('Rendimiento seco de la última temporada original', output['dry_yield_t_ha'][-1], 't/ha')
    if model == 'RothC_Py':
        return result('Carbono orgánico final del suelo, ejemplo original',
                      output['outputs']['year']['final_soc_t_C_ha'], 't C/ha')
    if model == 'Banana-N':
        return result('Rendimiento del ejemplo sintético original',
                      output['adapter_result']['outputs']['Yield_kg_ha'], 'kg/ha')
    if model == 'SIMPLE':
        return result('Rendimiento original de tomate', output['yield'], 'unidad nativa del ejemplo')
    if model == 'DSSAT':
        return result('Materia seca de grano del ejemplo sintético', output['final_GWAD_kg_ha'], 'kg/ha')
    raise ValueError('Unknown native reference')


def process(model, area_ha, crop, location, *, provider):
    """Run a native model on resolved study-zone data, with a separate audit record.

    Provider(model, crop, location) returns {'inputs': native kwargs,
    'provenance': source references, 'scope': interpretation}. A provider is
    specific to the scientific model: a generic coefficient cannot replace it.
    """
    area = finite(area_ha, positive=True)
    resolved = provider(model, crop, location)
    provenance = resolved['provenance']
    if not provenance or not resolved.get('scope'):
        raise ValueError('Native inputs require source provenance and scope')
    inputs = dict(resolved['inputs'])
    if model == 'AquaCrop-OSPy':
        from models.agriculture.aquacrop import simulate
        data = simulate(**inputs)
        rates = data['Dry yield (tonne/ha)'].tolist()
        value = result('Producción seca · última temporada simulada', area * finite(rates[-1]), 't')
        details = {'seasons': len(rates), 'yield_t_ha': rates}
    elif model == 'RothC_Py':
        from models.carbon.rothc import simulate
        data = simulate(**inputs)['year']
        # Require the provider to specify two comparable annual output rows.
        # Equilibrium/spin-up rows cannot be treated as actual annual capture.
        first, last = resolved['comparison_rows']
        if first < 0 or last != first + 1 or last >= len(data):
            raise ValueError('Two consecutive annual output rows required')
        years = [int(data['Year'].iloc[i]) for i in (first, last)]
        months = [int(data['Month'].iloc[i]) for i in (first, last)]
        if years[1] != years[0]+1 or months != [12,12] or years[0] < 1000:
            raise ValueError('Comparison must use consecutive calendar-year ends, excluding spin-up')
        a, b = [finite(data['SOC_t_C_ha'].iloc[i]) for i in (first, last)]
        value = result('Variación anual de carbono orgánico del suelo', (b-a)*area*44/12, 't CO₂/año')
        details = {'initial_soc_t_C_ha': a, 'final_soc_t_C_ha': b,
                   'comparison_rows': [first, last], 'comparison_years': years, 'scope': 'soil stock change, not total ecosystem capture'}
    elif model == 'Banana-N':
        from models.agriculture.banana_n import simulate
        details = simulate(**inputs)
        rate = finite(details['outputs']['Yield_kg_ha'])
        value = result('Producción simulada', area*rate/1000, 't')
    elif model == 'DSSAT':
        from models.agriculture.dssat import simulate
        data = simulate(**inputs)
        # Grain dry weight (GWAD) is a physically different output from biomass.
        rows = data['PlantGro']
        if rows.empty or 'GWAD' not in rows:
            raise ValueError('Native DSSAT GWAD missing: grain yield cannot be inferred')
        rate = finite(rows['GWAD'].iloc[-1])
        value = result('Materia seca de grano simulada al último día', area*rate/1000, 't')
        details = {'rows': len(rows), 'GWAD_kg_ha': rate}
    elif model == 'SIMPLE':
        from models.agriculture.simple import simulate
        details = simulate(**inputs)
        # No conversion to t/ha until the exact upstream output unit is verified.
        value = result('Rendimiento SIMPLE simulado', details['yield'], 'unidad nativa del modelo')
    else:
        raise ValueError('Native process model not implemented')
    return value, {'model': model, 'location': location, 'crop': crop, 'area_ha': area,
                   'source_inputs': provenance, 'scope': resolved['scope'], 'native': details}


def calculate(model, *inputs, mode='production', **kwargs):
    """Public result only; retain the companion metadata through evaluate()."""
    return evaluate(model, *inputs, mode=mode, **kwargs)[0]


def evaluate(model, *inputs, mode='production', **kwargs):
    if model in NATIVE_EXPANSION:
        from importlib import import_module
        module=import_module({'CBM-CFS3':'calculators.cbm',
                              'CLIMADA':'calculators.climate_impact',
                              'Oasis LMF':'calculators.oasis',
                              '3-PG':'calculators.threepg',
                              'MINIP':'calculators.minip'}[model])
        if mode == 'reference' and not inputs:
            if model == '3-PG':
                return module.reference(kwargs['upstream'])
            if not kwargs:
                return module.reference()
        if mode == 'territorial':
            return module.evaluate(*inputs,**kwargs)
        raise ValueError('Use reference or territorial mode for this model')
    if model in NUTRIENT_MODELS:
        from calculators import quefts
        if mode == 'reference' and not inputs:
            return quefts.reference(kwargs['upstream'])
        if mode == 'territorial':
            return quefts.evaluate(*inputs,**kwargs)
        raise ValueError('Use reference or territorial mode for QUEFTS')
    if model in CARBON_MODELS:
        if model == 'Yasso':
            from calculators import yasso
            if mode == 'reference' and not inputs and not kwargs:
                return yasso.reference()
            if mode == 'territorial':
                return yasso.evaluate(*inputs, **kwargs)
        else:
            from calculators import carbon_models
            if mode == 'reference' and not inputs and not kwargs:
                return carbon_models.reference(model)
            if mode == 'territorial':
                return carbon_models.evaluate(model,*inputs,**kwargs)
        raise ValueError('Use reference or territorial mode for this carbon model')
    if mode == 'reference':
        if model in FORECAST_MODELS:
            return forecast_reference(model, *inputs, **kwargs)
        if inputs:
            raise ValueError('Reference mode uses the original fixture, not user inputs')
        native = reference(model, **kwargs)
        return _reference_value(model, native), {'model': model, 'native': native}
    if model in FORECAST_MODELS:
        if mode == 'production':
            return production(model, *inputs, **kwargs)
        if mode == 'territorial':
            return territorial_forecast(model, *inputs, **kwargs)
    if model in PROCESS_MODELS and mode == 'territorial':
        return process(model, *inputs, **kwargs)
    raise ValueError('Unsupported query for this native model')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', choices=FORECAST_MODELS+PROCESS_MODELS+CARBON_MODELS+NUTRIENT_MODELS+NATIVE_EXPANSION)
    parser.add_argument('mode', choices=('production','territorial','reference'))
    parser.add_argument('inputs', nargs='*')
    parser.add_argument('--year', type=int)
    parser.add_argument('--source-dir')
    parser.add_argument('--local-files-only', action='store_true')
    parser.add_argument('--audit')
    args = parser.parse_args()
    options = {}
    if args.mode == 'reference':
        if args.model in FORECAST_MODELS:
            options['local_files_only'] = args.local_files_only
        elif args.model == '3-PG' or args.model not in CARBON_MODELS+NATIVE_EXPANSION:
            options['upstream'] = args.source_dir
    else:
        if args.model not in FORECAST_MODELS:
            parser.error('Process calculators require an internally configured native provider via Python API')
        options['local_files_only'] = args.local_files_only
        if args.year is not None:
            options['year'] = args.year
    value, metadata = evaluate(args.model, *args.inputs, mode=args.mode, **options)
    print(json.dumps(value, ensure_ascii=False, allow_nan=False))
    if args.audit:
        Path(args.audit).write_text(json.dumps(metadata, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()

