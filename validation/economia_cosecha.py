"""Pronóstico de precios de café e insumos con los modelos ya integrados en DeltaX-AI. Referencias internacionales mensuales, sin calibración local."""
import csv,datetime,io,json,math,sys
import requests
from models.forecasting.external import chronos3_forecast,timesfm_forecast
SERIES={'PCOFFOTMUSDM':'Café arábica, precio internacional, centavos de dólar por libra','PUREAUSDM':'Urea, dólares por tonelada métrica','PDAPUSDM':'Fosfato diamónico, dólares por tonelada métrica','POILBREUSDM':'Petróleo Brent, dólares por barril'}
MODELOS={'Chronos 3 tiny':chronos3_forecast,'TimesFM 2.5':timesfm_forecast}
def lee(k):
    r=requests.get('https://fred.stlouisfed.org/graph/fredgraph.csv',params={'id':k},timeout=90); r.raise_for_status(); o=[]
    for a in csv.DictReader(io.StringIO(r.text)):
        try:o.append((a.get('observation_date',a.get('DATE'))[:7],float(a[k])))
        except (ValueError,KeyError):continue
    m=[int(d[:4])*12+int(d[5:])-1 for d,_ in o]
    if not o or any(b-a!=1 for a,b in zip(m,m[1:])) or any(not math.isfinite(v) or v<=0 for _,v in o):raise ValueError('Serie mensual con vacíos: '+k)
    return o
et=lambda i:f'{i//12:04d}-{i%12+1:02d}'
def main(salida):
    out={'schema':'deltax.harvest-economics-forecast/1','generated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),'source':'Fondo Monetario Internacional, Primary Commodity Prices, vía FRED','scope':'referencia internacional; no es precio en finca ni costo local','series':{}}
    for k,n in SERIES.items():
        o=lee(k); v=[x for _,x in o]; u=int(o[-1][0][:4])*12+int(o[-1][0][5:])-1; h=2027*12+11-u; s={'name':n,'last':o[-1][0],'history':o[-60:],'models':{}}
        for m,f in MODELOS.items():
            p=f(v,h); e=[]
            for c in range(3):                       # validación: tres orígenes, doce meses cada uno
                q=len(v)-12*(c+1); g=f(v[:q],12)['point']; e+=[(abs(a-b)/b,abs(v[q-1]-b)/b) for a,b in zip(g,v[q:q+12])]
            s['models'][m]={'monthly':{et(u+1+i):round(x,4) for i,x in enumerate(p['point'])},'levels':p['levels'],'quantiles':{et(u+1+i):[round(z,4) for z in x] for i,x in enumerate(p['quantiles'])},'mape':sum(a for a,_ in e)/len(e),'mape_persistence':sum(b for _,b in e)/len(e),'revision':p['revision']}
        out['series'][k]=s; print(k,o[-1],{m:(list(x['monthly'].items())[-1],round(x['mape'],3),round(x['mape_persistence'],3)) for m,x in s['models'].items()})
    with open(salida,'w') as g:json.dump(out,g,ensure_ascii=False,indent=1,allow_nan=False)
if __name__=='__main__':main(sys.argv[1])
