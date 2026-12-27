"""Fast indicators calculated from previously executed native coffee simulations.

No new R inference is implied. The service supplies the current territory's
manifest and verified native artifact; the user supplies area and territory.
Native DynACof daily fluxes and CAF2021 system stock differences remain distinct.
"""
import csv
import hashlib
import io
import json
import math
import zipfile
from datetime import date,timedelta
from pathlib import Path

DYN_DOC = 'https://github.com/VEZY/DynACof/blob/dbe67964825edffda1b42b4de2f05d38f37eedbe/man/DynACof.Rd'


def _read_csv(raw):
    return list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))


def _number(row, key):
    n = float(row[key])
    if not math.isfinite(n):
        raise ValueError(f'Non-finite native output: {key}')
    return n


def _dates(rows):
    result = {date.fromisoformat(r['date']):r for r in rows}
    if len(result)!=len(rows):
        raise ValueError('Duplicate dates in native output')
    return result


def _require(daily, start, end):
    desired = [start+timedelta(days=i) for i in range((end-start).days)]
    if any(d not in daily for d in desired):
        raise ValueError('Native output lacks a complete calendar year')
    return [daily[d] for d in desired]


def _range(metric, values, unit):
    if not values or not all(math.isfinite(x) for x in values):
        raise ValueError('No valid native scenarios')
    return {'metric':metric,'minimum':min(values),'maximum':max(values),'unit':unit}


def dynacof_reference(artifact):
    """Recalculate original reference numerical checks from all 731 daily rows."""
    with zipfile.ZipFile(artifact) as z:
        rows = _read_csv(z.read('daily.csv'))
        expected = _read_csv(z.read('numerical-checks.csv'))
        revision = z.read('source.txt').decode().strip()
    checks = {}
    for r in expected:
        v = r['variable']
        values = [_number(row,v) for row in rows]
        actual = {'rows':len(values),'min':min(values),'max':max(values),
                  'mean':math.fsum(values)/len(values),'sum':math.fsum(values)}
        checks[v] = {'actual':actual,'expected':{k:float(r[k]) for k in actual},
                     'max_absolute_difference':max(abs(actual[k]-float(r[k])) for k in actual)}
    return {'source_revision':revision,'checks':checks,
            'scope':'Numeric re-aggregation of previously executed original example, not new native R execution'}


def evaluate(model,area_ha,territory,*,provider,year):
    """Resolve and aggregate native results for all scenarios in the manifest.

    provider(model,territory) -> {'manifest': parsed official JSON,
    'artifact': path to verified ZIP archive}. No archive copies are committed.
    The scenario range is an envelope, not a confidence interval or a claim
    about actual planting distribution.
    """
    if isinstance(area_ha,bool) or not math.isfinite(float(area_ha)) or float(area_ha)<=0:
        raise ValueError('Positive finite area required')
    area = float(area_ha)
    if model not in ('DynACof','CAF2021'):
        raise ValueError('Unsupported native model')
    supplied = provider(model,territory)
    manifest = supplied['manifest']
    if manifest['territory']!=territory:
        raise ValueError('Artifact belongs to a different territory')
    artifact=Path(supplied['artifact'])
    digest=hashlib.sha256(artifact.read_bytes()).hexdigest()
    if digest!=manifest['artifact_sha256']:
        raise ValueError('Unexpected native artifact digest')
    start,end=date(int(year),1,1),date(int(year)+1,1,1)
    entries=[]
    with zipfile.ZipFile(artifact) as z:
        for spec in manifest['results']:
            weather=Path(spec['weather']).stem
            prefix=f"{model.lower()}/{weather}/{spec['scenario']}/"
            raw=z.read(prefix+'daily.csv')
            if hashlib.sha256(raw).hexdigest()!=spec['daily_csv_sha256']:
                raise ValueError('Native CSV checksum differs from manifest')
            rows=_read_csv(raw)
            if len(rows)!=spec['days']:
                raise ValueError('Unexpected native CSV row count')
            daily=_dates(rows)
            period=_require(daily,start,end)
            entry={'weather':spec['weather'],'scenario':spec['scenario'],'days':len(period)}
            if model=='DynACof':
                # g C / m2 / day -> total tonnes CO2 on requested hectares.
                scale=area*0.01*44/12
                entry.update(gpp_t_co2=math.fsum(_number(r,'GPP') for r in period)*scale,
                             npp_t_co2=math.fsum(_number(r,'NPP') for r in period)*scale)
            else:
                # kg C / m2 -> tonnes C / ha, then mass CO2 equivalent.
                # Comparable annual endpoints; model-reported coffee, tree and
                # soil carbon pools, not snapshot stock and not verified credits.
                if end not in daily:
                    raise ValueError('CAF needs the next January 1 stock endpoint')
                unit_rows=_read_csv(z.read(prefix+'units.csv'))
                units={r['variable']:r['unit'] for r in unit_rows}
                pools=('C_f','CT_f','Csoil_f')
                if any(units.get(k)!='(kgC m-2)' for k in pools):
                    raise ValueError('Unexpected CAF stock units')
                differences={k:_number(daily[end],k)-_number(daily[start],k) for k in pools}
                entry.update(system_stock_change_t_co2=math.fsum(differences.values())*area*10*44/12,
                             pool_changes_kg_C_m2=differences)
            entries.append(entry)
    evidence={'model':model,'territory':territory,'area_ha':area,'year':int(year),
              'artifact_id':manifest['artifact_id'],'artifact_sha256':digest,
              'run':manifest['execution_run'],'native_revision':manifest['original_revision'],
              'scope':manifest['scope'],'scenarios':entries,'new_native_run':False}
    if model=='DynACof':
        evidence['units_source']=DYN_DOC
        results=[_range('Fotosíntesis bruta del café · '+str(year),[r['gpp_t_co2'] for r in entries],'t CO₂/año'),
                 _range('Productividad primaria neta del café · '+str(year),[r['npp_t_co2'] for r in entries],'t CO₂/año')]
    else:
        results=[_range('Variación del carbono del sistema (café, árbol y suelo) · '+str(year),
                        [r['system_stock_change_t_co2'] for r in entries],'t CO₂/año')]
    return results,evidence


def calculate(model,area_ha,territory,*,provider,year):
    return evaluate(model,area_ha,territory,provider=provider,year=year)[0]


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('model',choices=('DynACof','CAF2021'))
    p.add_argument('area',type=float)
    p.add_argument('territory')
    p.add_argument('--year',type=int,required=True)
    p.add_argument('--artifact',required=True)
    p.add_argument('--manifest',required=True)
    p.add_argument('--audit')
    a=p.parse_args()
    resolver=lambda *args:{'artifact':a.artifact,'manifest':json.loads(Path(a.manifest).read_text())}
    results,evidence=evaluate(a.model,a.area,a.territory,provider=resolver,year=a.year)
    print(json.dumps(results,ensure_ascii=False,allow_nan=False))
    if a.audit:Path(a.audit).write_text(json.dumps(evidence,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def coffee_growth_age(height_m, basal_diameter_cm=None, cultivation='unknown', *, engine=None):
    """CR2024 original published logistic curves from DeltaX-CoffeeProbability.

    Deploy with that repository's growth_logistic module installed on the
    service path, or inject its authorized callable. Never recode the curves.
    Return only the original study-window equivalent-age scenario envelope.
    """
    if engine is None:
        from growth_logistic import estimate as engine
    native = engine(height_m=float(height_m) if height_m is not None else None,
                    basal_diameter_cm=float(basal_diameter_cm) if basal_diameter_cm is not None else None,
                    cultivation=cultivation)
    low,high=native['study_weeks']
    admissible=[r for r in native['scenarios'] if all(
        t is None or low-1e-9<=t<=high+1e-9 for t in (r['height_weeks'],r['diameter_weeks']))]
    ages=[t for r in admissible for t in (r['height_weeks'],r['diameter_weeks']) if t is not None]
    metric='Edad equivalente por tamaño (escenarios del estudio)'
    if ages:
        return _range(metric,ages,'semanas'), {'source':native['source'],'scenarios':admissible,
            'chronological_age_confirmed':False,'locally_validated':False}
    return {'metric':metric,'minimum':None,'maximum':None,'unit':'semanas'}, {
        'source':native['source'],'scenarios':[],'chronological_age_confirmed':False,'locally_validated':False}
