"""Monthly territorial series published by DeltaX-EarthEngine for every territory of the DeltaX-MRV master.

Nothing is copied here: each call reads the current publication, so a change in the master reaches the
forecasts through the recalculated series. Values are exploratory model stocks, not CO2 fluxes.
"""
import json
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import urlopen

BASE = 'https://raw.githubusercontent.com/CarlosVargasM/DeltaX-EarthEngine/main/site/territorial-stock/'
UNITS = {'ndvi_mean': '1', 'biomass_t_ha': 't/ha', 'co2_t_ha': 't CO2/ha stored'}


def _read(name, loader=None):
    if loader is not None:
        return json.loads(loader(name))
    for wait in (2, 5, 15, None):  # Temporary failures of the publication; any other answer is final.
        try:
            with urlopen(BASE + quote(name), timeout=60) as response:
                return json.load(response)
        except (HTTPError, URLError, TimeoutError) as error:
            if wait is None or getattr(error, 'code', 503) not in (429, 500, 502, 503, 504):
                raise
            time.sleep(wait)


def territories(loader=None):
    return [row['id'] for row in _read('index.json', loader)]


def monthly_series(territory, variable, loader=None):
    """Rows for models.forecasting.run: complete calculated months only; a gap is left for run() to reject."""
    if variable not in UNITS:
        raise ValueError('Per-hectare variable required: ' + ', '.join(UNITS))
    data = _read(territory + '.json', loader)
    if data.get('schema') != 'deltax.territorial-stock/1' or data['territory']['id'] != territory:
        raise ValueError('Unexpected territorial series')
    rows = [{'month': m['month'], 'value': m[variable], 'coverage_pct': m.get('coverage_pct')} for m in data['months']
            if m['status'] == 'calculated' and not m['partial']]
    if not rows:
        raise ValueError('No complete month calculated for ' + territory)
    return rows, {'source': BASE + territory + '.json', 'unit': UNITS[variable],
                  'geometry_sha256': data['territory']['geometry_sha256'], 'interpretation': data['interpretation']}
