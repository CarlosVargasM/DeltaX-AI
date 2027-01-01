"""Dos pruebas con los modelos de DeltaX-AI, sin cambiar su código ni sus revisiones.
 A) Vigor (NDVI): la comparación original usó 11 cooperativas. Aquí se repite, con los mismos tres cortes de seis meses,
    sobre la serie mensual de 84 meses de Sentinel-2 que el tablero ya muestra.
    Entran los territorios con dos meses sin dato o menos.
 B) Clima en la cosecha: ¿el rendimiento nacional de café se predice mejor si se añade el clima? Origen móvil, 2012–2024, con el clima ya observado.
Uso: HF_HOME=... python3 modelos/vigor_84.py"""
import sys,json,statistics as st
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[2]; C=R/'repos/_contenido'; sys.path.insert(0,str(C/'DeltaX-AI'))
from models.forecasting.external import chronos3_forecast,chronos_forecast,timesfm_forecast
F={'Chronos 3 tiny':chronos3_forecast,'TimesFM 2.5':timesfm_forecast,'Chronos T5 small':chronos_forecast}
def pred(f,s,h):
    o=f(s,h,local_files_only=True); L=o['levels']; return o['point'],[q[L.index(.1)] for q in o['quantiles']],[q[L.index(.9)] for q in o['quantiles']]
X=json.loads((R/'v6/fuentes/x.json').read_text())['s2']; M=X['m']; FIN=M.index('2026-11')+1; H=6
t,ex,fut,hue={},{},{},{}
for i,v in sorted(X['v']['NDVI'].items()):
    w=v[:FIN]; h=[k for k,z in enumerate(w) if z is None]
    if len(h)>2: ex[i]=[len(h),len(w)]; continue
    # Un mes sin dato entra al entrenamiento como la media de ese mes en los otros años. Nunca se evalúa contra él.
    s=[z if z is not None else round(st.mean(q for j,q in enumerate(w) if j%12==k%12 and q is not None),4) for k,z in enumerate(w)]; hue[i]=[M[k] for k in h]
    m=M[FIN-len(s):FIN]; t[i]=[]
    for k in range(3):
        c=len(s)-H*(k+1)
        assert not any(z is None for z in w[c:c+H])
        a,y=s[:c],s[c:c+H]; r={'persistence':[a[-1]]*H,'seasonal_naive':a[-12:-12+H]}; b={}
        for n,f in F.items(): p,lo,hi=pred(f,a,H); r[n]=p; b[n]=sum(l<=w<=u for l,w,u in zip(lo,y,hi))
        t[i].append({'p':[m[c],m[c+H-1]],'n':c,'e':{n:[round(st.mean(abs(x-w) for x,w in zip(p,y)),4),round(st.mean(x-w for x,w in zip(p,y)),4),b.get(n)] for n,p in r.items()}})
    fut[i]={n:[round(float(x),4) for x in pred(f,s,H)[0]] for n,f in list(F.items())[:2]}|{'seasonal_naive':s[-12:-12+H]}
Q=[q for v in t.values() for q in v]; res={}
for n in Q[0]['e']:
    e=[q['e'][n] for q in Q]; res[n]=[round(st.mean(a[0] for a in e),5),round(st.mean(a[1] for a in e),4),sum(q['e'][n][0]<q['e']['seasonal_naive'][0] for q in Q),None if e[0][2] is None else round(sum(a[2] for a in e)/(H*len(e)),3),len(e)]
print('vigor',len(t),'territorios',len(Q),'pruebas',res,'sin serie',ex)
# B
K=json.loads((R/'v6/datos/cosecha_clima.json').read_text())['climate']['years']; fa=json.loads((C/'DeltaX-FinancialIntelligence/docs/data/faostat-crops/222.json').read_text())['items']['656']['observations']
Y={o['year']:o['production_t']/o['harvested_area_ha'] for o in fa if o.get('harvested_area_ha') and o.get('production_t')}
def clima(y):   # anomalía del año y aprendida solo con años hasta y-2
    A=[a for a in sorted(Y) if 1982<=a<=y-2 and str(a) in K]; g=np.array(A,float); w=np.array([Y[a] for a in A]); tr=np.polyfit(g,w,1); d=w/np.polyval(tr,g)-1
    f=lambda a:K[str(a)]+K[str(a-1)]; Z=np.array([f(a) for a in A],float); mu,sd=Z.mean(0),Z.std(0)+1e-9; Z=(Z-mu)/sd
    return float(((np.array(f(y))-mu)/sd)@np.linalg.solve(Z.T@Z+10*np.eye(Z.shape[1]),Z.T@d))
P=[]
for y in range(2012,max(Y)+1):
    s=[Y[a] for a in sorted(Y) if a<=y-2]; ia=st.mean(pred(f,s,2)[0][1] for f in list(F.values())[:2]); P.append([y,round(ia,4),round(ia*(1+clima(y)),4),round(Y[y],4)])
mp=lambda k:round(100*st.mean(abs(q[k]-q[3])/q[3] for q in P),1)
out={'schema':'deltax.pruebas-ia/1','fuente':'Sentinel-2, media mensual por territorio (DeltaX-MRV); modelos de DeltaX-AI','fin':'2026-11','horizonte':H,'s':res,'t':t,'x':ex,'h':{i:m for i,m in hue.items() if m},'f':fut,'clima':{'anios':[P[0][0],P[-1][0]],'n':len(P),'mape_ia':mp(1),'mape_ia_clima':mp(2),'gana_clima':sum(abs(q[2]-q[3])<abs(q[1]-q[3]) for q in P),'pares':P}}
(R/'v6/fuentes/vigor_84.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))); print('clima',{k:v for k,v in out['clima'].items() if k!='pares'})
