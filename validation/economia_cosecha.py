"""Pronóstico de precios de café e insumos con los modelos ya integrados en DeltaX-AI. Referencias internacionales mensuales, sin calibración local."""
import csv,datetime,io,json,math,sys
import requests
from models.forecasting.external import chronos3_forecast,timesfm_forecast
SERIES={'PCOFFOTMUSDM':'Café arábica, precio internacional, centavos de dólar por libra','PFERTINDEXM':'Índice de precios de fertilizantes','PUREAUSDM':'Urea, dólares por tonelada métrica','POILBREUSDM':'Petróleo Brent, dólares por barril'}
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
        try:o=lee(k)
        except Exception as e:
            out['series'][k]={'name':n,'status':'unavailable','reason':str(e)[:160]};print(k,'no disponible');continue
        v=[x for _,x in o]; u=int(o[-1][0][:4])*12+int(o[-1][0][5:])-1; h=2027*12+11-u; s={'name':n,'last':o[-1][0],'history':o[-60:],'models':{}}
        for m,f in MODELOS.items():
            p=f(v,h); e=[]
            for c in range(3):                       # validación: tres orígenes, doce meses cada uno
                q=len(v)-12*(c+1); g=f(v[:q],12)['point']; e+=[(abs(a-b)/b,abs(v[q-1]-b)/b) for a,b in zip(g,v[q:q+12])]
            s['models'][m]={'monthly':{et(u+1+i):round(x,4) for i,x in enumerate(p['point'])},'levels':p['levels'],'quantiles':{et(u+1+i):[round(z,4) for z in x] for i,x in enumerate(p['quantiles'])},'mape':sum(a for a,_ in e)/len(e),'mape_persistence':sum(b for _,b in e)/len(e),'revision':p['revision']}
        out['series'][k]=s; print(k,o[-1],{m:(list(x['monthly'].items())[-1],round(x['mape'],3),round(x['mape_persistence'],3)) for m,x in s['models'].items()})
    # Inflación anual de El Salvador (Banco Mundial vía FRED): actualiza el costo de la campaña 2020/2021 hasta 2027
    r=requests.get('https://fred.stlouisfed.org/graph/fredgraph.csv',params={'id':'FPCPITOTLZGSLV'},timeout=90);r.raise_for_status()
    infl=[(int(a.get('observation_date',a.get('DATE'))[:4]),float(a['FPCPITOTLZGSLV'])) for a in csv.DictReader(io.StringIO(r.text)) if a['FPCPITOTLZGSLV'] not in('','.')]
    assert all(b[0]-a[0]==1 for a,b in zip(infl,infl[1:]))
    out['inflation_SV']={'source':'Banco Mundial, inflación al consumidor, vía FRED FPCPITOTLZGSLV','unit':'%','history':infl[-20:],'models':{m:{str(infl[-1][0]+1+i):round(v,4) for i,v in enumerate(f([v for _,v in infl],2027-infl[-1][0])['point'])} for m,f in MODELOS.items()}}
    print('inflación',infl[-3:],out['inflation_SV']['models'])
    # Rendimientos y precios al productor de El Salvador: mismos datos FAOSTAT y mismos modelos que production_forecast
    raw='https://raw.githubusercontent.com/CarlosVargasM/DeltaX-FinancialIntelligence/main/docs/data/'
    cr=requests.get(raw+'faostat-crops/222.json',timeout=90).json()['items'];pp=requests.get(raw+'faostat-producer-prices/222.json',timeout=90).json()['items'];out['crops_SV']={}
    def cola(o):
        i=len(o)-1
        while i and o[i][0]-o[i-1][0]==1:i-=1
        return o[i:]
    for n,k in {'café':'656','cacao':'661','maíz':'56','frijol':'176','caña':'156','plátano':'489','yuca':'125','banano':'486','papaya':'600','elote':'446','pepino':'397'}.items():
        y=cola([(o['year'],o['production_t']/o['harvested_area_ha']) for o in cr[k]['observations'] if o.get('harvested_area_ha') and o.get('production_t')]);q=cola(sorted((o['year'],o['value']) for o in pp.get(k,{}).get('5532',[])))
        e={'yield_t_ha':{'history':[[a,round(b,4)] for a,b in y[-15:]],'models':{m:round(f([b for _,b in y],2027-y[-1][0])['point'][-1],5) for m,f in MODELOS.items()}}}
        if len(q)>=8:e['producer_price_usd_t']={'history':q[-12:],'models':{m:round(f([b for _,b in q],2027-q[-1][0])['point'][-1],3) for m,f in MODELOS.items()}}
        out['crops_SV'][n]=e;print(n,e['yield_t_ha']['models'],e.get('producer_price_usd_t',{}).get('models'))
    with open(salida,'w') as g:json.dump(out,g,ensure_ascii=False,indent=1,allow_nan=False)
if __name__=='__main__':main(sys.argv[1])
