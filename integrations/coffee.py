"""Consume pinned CoffeeProbability results without copying territorial data."""
import json
import re
from datetime import date
from urllib.request import urlopen

BASE='https://raw.githubusercontent.com/CarlosVargasM/DeltaX-CoffeeProbability/b6f8b86379f35b8c99c2b4caf1bcdf390700cb5e/'
REFERENCES={
    'CAF2021': ('data/sv05-caf2021-paired-simulation.json',172,'e752e2024c420cb1f4518fcfc29010fa65670afd','23ae83dee3b5721a6c44b2a87985be4f5381d6e2c35fba87d7e9dfeadae59b6a'),
    'DynACof': ('data/sv05-dynacof-paired-simulation.json',162,'dbe67964825edffda1b42b4de2f05d38f37eedbe','15f57ccb25905451394af95ad6ad45cc1a184ad51e6ff71fc7a17e55185189c6'),
}
def validate_pair(name, data):
    path,cols,revision,digest=REFERENCES[name]
    if data['territory']!='SV-05' or data['execution_run']!=50494215181 or data['original_revision']!=revision or data['artifact_sha256']!=digest:
        raise ValueError('unexpected territorial simulation provenance')
    start,end=map(date.fromisoformat,data['period'])
    if [start.isoformat(),end.isoformat()]!=['2025-01-01','2026-04-30']:
        raise ValueError('unexpected period')
    days=(end-start).days+1
    results=data['results']
    cells={r['weather'] for r in results}
    if len(cells)!=2 or len(results)!=4 or {(r['weather'],r['scenario']) for r in results}!={(cell,scenario) for cell in cells for scenario in ('shade','full_sun')}:
        raise ValueError('incomplete pair of scenarios')
    for r in results:
        if r['days']!=days or r['variables']!=(249 if name=='DynACof' and r['scenario']=='shade' else cols) or not r['metrics'] or not re.fullmatch('[a-f0-9]{64}',r['daily_csv_sha256']):
            raise ValueError('invalid scenario dimensions or digest')
    return {'model':name,'source':BASE+path,'execution_run':data['execution_run'],
            'artifact_id':data['artifact_id'],'artifact_sha256':digest,'scenarios':len(results),
            'days_per_scenario':days,'variables_by_scenario':{'shade':249 if name=='DynACof' else cols,'full_sun':cols},'scope':data['scope'],'period':data['period']}

def read_pair(name, loader=None):
    """Default reads pinned raw JSON; private repos may pass an authorized loader."""
    path=REFERENCES[name][0]
    if loader is None:
        with urlopen(BASE+path,timeout=30) as response:
            data=json.load(response)
    else:
        data=json.loads(loader(path))
    return {'evidence':validate_pair(name,data),'results':data['results']}
