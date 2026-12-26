"""Read the shared EarthEngine SoilGrids archive, without copying or querying ISRIC."""
import hashlib
import json
import math
from pathlib import Path
from urllib.request import urlopen

SOURCE = 'https://raw.githubusercontent.com/CarlosVargasM/DeltaX-EarthEngine/main/data/soilgrids/territories.json'
UNITS = {'phh2o':'pH', 'soc':'g/kg', 'bdod':'kg/dm3', 'sand':'%', 'silt':'%', 'clay':'%', 'cec':'cmol(c)/kg'}

def read_archive(source=SOURCE, *, loader=None):
    if loader is not None:
        raw = loader(source)
    elif str(source).startswith('https://'):
        with urlopen(source, timeout=60) as response:
            raw = response.read()
    else:
        raw = Path(source).read_bytes()
    if isinstance(raw, str):
        raw = raw.encode('utf-8')
    data = json.loads(raw)
    if data.get('schema') != 1 or data.get('source') != 'ISRIC SoilGrids 2.0':
        raise ValueError('Unexpected SoilGrids archive schema')
    if data.get('statistics') != ['mean','Q0.05','Q0.95']:
        raise ValueError('Unexpected statistics')
    for prop, unit in UNITS.items():
        if data['properties'][prop]['unit'] != unit:
            raise ValueError(f'Unexpected unit for {prop}')
    ids = [row['id'] for row in data['territories']]
    if len(set(ids)) != len(ids):
        raise ValueError('Duplicate territory in archive')
    for row in data['territories']:
        for prop in UNITS:
            values = row['values'][prop]
            if len(values) != len(data['depths_cm']):
                raise ValueError('Unexpected profile depth')
            if any(len(layer) != 3 or any(v is not None and
                    (isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v))
                    for v in layer) for layer in values):
                raise ValueError('Invalid profile value')
    return data, {'source':str(source), 'sha256':hashlib.sha256(raw).hexdigest(),
                  'retrieved_at':data['retrieved_at'], 'nature':data['nature'],
                  'resolution_m':data['resolution_m'], 'license':data['license']}

def profile(territory, *, source=SOURCE, loader=None):
    """Native numeric profile. Nulls remain null; values are already converted."""
    data, provenance = read_archive(source, loader=loader)
    row = next((r for r in data['territories'] if r['id']==territory), None)
    if row is None:
        raise ValueError('Territory not found in shared source')
    return {'territory':territory, 'status':row['status'], 'depths_cm':data['depths_cm'],
            'properties':{k:{'unit':unit,'values':[
                dict(zip(data['statistics'], layer)) for layer in row['values'][k]]}
                for k,unit in UNITS.items()},
            'reference':{'latitude':row['latitude'],'longitude':row['longitude']},
            'provenance':provenance}
