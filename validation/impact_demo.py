"""Reproducible live reference and demo arithmetic checks (source archives are not copied)."""
import json
from calculators.automatic import calculate
from integrations.agricultural import SharedSources,COUNTRIES
from pathlib import Path
def main():
    s=SharedSources()
    queries=[('yield_risk',(crop,code)) for code in COUNTRIES for crop in ('café','cacao','maíz','banano')]
    queries+= [('cost',(500,crop,'PA')) for crop in ('café','maíz','arroz','plátano','cebolla','pitahaya')]
    queries +=[(op,(500,r['id']) if op=='soil_water' else (r['id'],)) for r in s.json(s.master) for op in ('soil_water','weather_vpd')]
    queries.append(('nitrogen_emissions',(500,100)))
    rows=[]
    for op,args in queries:
        try:
            result=calculate(op,*args,sources=s)
            rows.append({'operation':op,'inputs':args,'status':'executed','result':result})
        except (ValueError,KeyError,TypeError) as e:
            rows.append({'operation':op,'inputs':args,'status':'unavailable','reason':str(e)})
    return rows
if __name__=='__main__':print(json.dumps(main(),ensure_ascii=False,indent=2,allow_nan=False))
