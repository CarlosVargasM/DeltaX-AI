"""Development-only native inference verification, no training and no fixed production scope."""
import argparse,json,math
from pathlib import Path
from calculators.automatic import calculate
from integrations.agricultural import SharedSources
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--output',required=True)
    p.add_argument('--target-year',type=int,default=2027)
    a=p.parse_args()
    s=SharedSources()
    results=[]
    for country in ('El Salvador','Perú','República Dominicana','Panamá'):
        for crop in ('café','cacao','maíz','banano'):
            for model in ('Chronos 3 tiny','TimesFM 2.5'):
                try:
                    result=calculate('production_forecast',500,crop,country,sources=s,model=model,target_year=a.target_year)
                    assert math.isfinite(result['value'])
                    results.append({'country':country,'crop':crop,'area_ha':500,'model':model,'status':'executed','result':result})
                except Exception as exc:
                    results.append({'country':country,'crop':crop,'model':model,'status':'failed','reason':str(exc)})
    Path(a.output).write_text(json.dumps({'scope':'development inference test on national historical crop yields, not a new calibrated local model','results':results},ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'executed':sum(r['status']=='executed' for r in results),'total':len(results)}))
    if not all(r['status']=='executed' for r in results):raise SystemExit(1)
if __name__=='__main__':main()
