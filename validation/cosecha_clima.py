"""Efecto del clima en el rendimiento de El Salvador y proyección 2027 con clima.
Rendimiento anual FAOSTAT 1981-2024 y clima diario NASA POWER en las celdas de los territorios del maestro.
Validación con años no vistos y tres años de anticipación, igual que la proyección 2024->2027. Referencia nacional, sin calibración local."""
import datetime,json,math,sys
import numpy as np
from models.forecasting.external import chronos3_forecast,timesfm_forecast
from validation.clima_co2 import baja,power,mensual
AI={'Chronos 3 tiny':chronos3_forecast,'TimesFM 2.5':timesfm_forecast}
FAO='https://raw.githubusercontent.com/CarlosVargasM/DeltaX-FinancialIntelligence/main/docs/data/faostat-crops/222.json'
COD={'café':'656','cacao':'661','maíz':'56','frijol':'176','caña':'156','plátano':'489','yuca':'125','banano':'486'}
EPOCAS={'floracion':('rain_mm',(3,4,5)),'llenado':('rain_mm',(6,7,8)),'maduracion':('rain_mm',(9,10,11)),'calor':('temp_c',tuple(range(1,13)))}
LAM=10.;H=3;PRUEBA=15
def tabla(R,T):
    a=sorted({m[:4] for m in R}); o={}
    for y in a:
        f=[]
        for v,ms in EPOCAS.values():
            s=R if v=='rain_mm' else T; k=[s.get(f'{y}-{m:02d}') for m in ms]
            f.append(None if None in k else (sum(k) if v=='rain_mm' else sum(k)/len(k)))
        if None not in f:o[int(y)]=f
    return o
def ajuste(anos,r,F):
    X=np.array([F[y]+F[y-1] for y in anos]);m=X.mean(0);s=X.std(0);Z=(X-m)/s;r=np.array(r);b=np.linalg.solve(Z.T@Z+LAM*np.eye(Z.shape[1]),Z.T@(r-r.mean()))
    return m,s,b
efecto=lambda q,y,F:(np.array(F[y]+F[y-1])-q[0])/q[1]*q[2]
def main(sal,clima):
    C=json.load(open(clima)); cel=[k for k in C['cells'] if not k.startswith('9.0')]; R={};T={}
    for k in cel:
        la,lo=map(float,k.split(',')); W,_=power(la,lo,['T2M','PRECTOTCORR'],'19810101',datetime.date.today().strftime('%Y%m%d'))
        r=mensual(W['PRECTOTCORR'],True);t=mensual(W['T2M'],False)
        for n,s in(('rain_mm',r),('temp_c',t)):
            f=C['cells'][k][n]['forecast']['models']
            for m in f['TimesFM 2.5']:s.setdefault(m,sum(x[m] for x in f.values())/len(f))
        for m,v in r.items():R.setdefault(m,[]).append(v)
        for m,v in t.items():T.setdefault(m,[]).append(v)
    R={m:sum(v)/len(v) for m,v in R.items() if len(v)==len(cel)};T={m:sum(v)/len(v) for m,v in T.items() if len(v)==len(cel)}
    F=tabla(R,T); cr=baja(FAO).json()['items']; nor={e:[round(sum(F[y][i] for y in range(1991,2021))/30,2),round(F[2026][i],2),round(F[2027][i],2)] for i,e in enumerate(EPOCAS)}
    out={'schema':'deltax.harvest-climate/1','generated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),'scope':'rendimiento nacional de El Salvador; no es calibración de una cooperativa','sources':['FAOSTAT','NASA POWER'],'method':f'regresión ridge (lambda {LAM}) de la anomalía de rendimiento sobre lluvia por época y temperatura del año y del anterior; horizonte {H} años; {PRUEBA} años de prueba','climate':{'normal_2026_2027':nor,'years':{str(y):[round(x,2) for x in v] for y,v in F.items()}},'crops':{}}
    for c,cod in COD.items():
        Y={o['year']:o['production_t']/o['harvested_area_ha'] for o in cr[cod]['observations'] if o.get('harvested_area_ha') and o.get('production_t')}
        base=lambda y:float(np.median([Y[q] for q in range(y-H-4,y-H+1)])); an=[y for y in range(1982,2025) if y in Y and y in F and y-1 in F and all(q in Y for q in range(y-H-4,y-H+1))]
        r={y:math.log(Y[y]/base(y)) for y in an}; E={m:[] for m in ('mediana',*AI)};EC={m:[] for m in E}
        for y in an[-PRUEBA:]:
            tr=[a for a in an if a<=y-H]
            if len(tr)<15:continue
            q=ajuste(tr,[r[a] for a in tr],F); g=math.exp(float(efecto(q,y,F).sum())); h=[Y[a] for a in sorted(Y) if a<=y-H]
            for m,p in {'mediana':base(y),**{m:float(f(h,H)['point'][-1]) for m,f in AI.items()}}.items():
                E[m].append(abs(p-Y[y])/Y[y]);EC[m].append(abs(p*g-Y[y])/Y[y])
        q=ajuste(an,[r[a] for a in an],F); e=efecto(q,2027,F); h=[Y[a] for a in sorted(Y)]; n=len(EPOCAS)
        ll={y:F[y][0]+F[y][1]+F[y][2] for y in an}; o=sorted(an,key=ll.get); k=len(o)//3; med=lambda s:float(np.mean([Y[a]/np.mean([Y[b] for b in (a-1,a,a+1) if b in Y])-1 for a in s]))
        hi={m:float(f(h,2027-max(Y))['point'][-1]) for m,f in AI.items()}; g=math.exp(float(e.sum()))
        me=lambda X:{m:round(float(np.mean(v)),4) if v else None for m,v in X.items()}
        adopta=bool(E['mediana'] and sum(np.mean(EC[m]) for m in AI)<sum(np.mean(E[m]) for m in AI))      # solo se usa donde reduce el error medido
        out['crops'][c]={'last_year':max(Y),'effect_2027':round(g-1,4),'parts':{x:round(float(e[i]+e[i+n]),4) for i,x in enumerate(EPOCAS)},'yield_ai':{m:round(v,5) for m,v in hi.items()},'yield_with_climate':{m:round(v*g,5) for m,v in hi.items()},'mape':me(E),'mape_with_climate':me(EC),'adopted':adopta,'tests':len(E['mediana']),'dry_years':[round(med(o[:k]),4),o[:k][:6]],'wet_years':[round(med(o[-k:]),4),o[-k:][-6:]]}
        print(c,json.dumps(out['crops'][c],ensure_ascii=False),flush=True)
    json.dump(out,open(sal,'w'),ensure_ascii=False,indent=1,allow_nan=False)
if __name__=='__main__':main(*sys.argv[1:3])
