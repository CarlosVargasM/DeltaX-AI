"""Brecha 24: proyección de vigor (NDVI) en los tres parques, con los mismos modelos y revisiones de DeltaX-AI que modelos/vigor_84.py.
Los parques tienen de 6 a 8 meses sin vista clara en 83. Cada uno entra al entrenamiento como la media de ese mes en los demás años ANTERIORES al corte; nunca se usa para calificar.
Se hacen seis cortes de seis meses, sin traslape. Uso: HF_HOME=... vigor_parques.py -> fuentes/vigor_parques.json"""
import json,statistics as st,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(R/'repos/_contenido/DeltaX-AI'))
from models.forecasting.external import chronos3_forecast,timesfm_forecast
F={'Chronos 3 tiny':chronos3_forecast,'TimesFM 2.5':timesfm_forecast}; X=json.loads((R/'v6/fuentes/x.json').read_text())['s2']; M=X['m']; FIN=M.index('2026-11')+1; H=6; T={}; FU={}; HU={}
def llena(w):
    o=[]
    for k,z in enumerate(w):
        if z is None: q=[v for j,v in enumerate(w) if j%12==k%12 and v is not None]; z=st.mean(q) if q else st.mean(v for v in w if v is not None)
        o.append(round(z,4))
    return o
for i in('PA-PNM-01','PA-ANCON-01','PA-BIOMUSEO-01'):
    w=X['v']['NDVI'][i][:FIN]; HU[i]=[M[k] for k,z in enumerate(w) if z is None]; T[i]=[]
    for k in range(6):
        c=len(w)-H*(k+1); a=llena(w[:c]); y=w[c:c+H]; r={'persistence':[a[-1]]*H,'seasonal_naive':a[-12:-12+H],'mes_medio':[st.mean(a[j] for j in range(len(a)) if j%12==(c+q)%12) for q in range(H)]}; b={}
        for n,f in F.items():
            o=f(a,H,local_files_only=True); L=o['levels']; r[n]=o['point']; b[n]=sum(q[L.index(.1)]<=v<=q[L.index(.9)] for q,v in zip(o['quantiles'],y) if v is not None)
        V=[j for j,v in enumerate(y) if v is not None]; T[i].append({'p':[M[c],M[c+H-1]],'n':len(V),'e':{n:[round(st.mean(abs(p[j]-y[j]) for j in V),4),b.get(n),round(st.mean(p[j]-y[j] for j in V),4)] for n,p in r.items()}})
    a=llena(w); FU[i]={n:[round(float(v),4) for v in f(a,H,local_files_only=True)['point']] for n,f in F.items()}|{'seasonal_naive':a[-12:-12+H]}
Q=[q for v in T.values() for q in v]; s={n:[round(sum(q['e'][n][0]*q['n'] for q in Q)/sum(q['n'] for q in Q),4),round(sum(q['e'][n][2]*q['n'] for q in Q)/sum(q['n'] for q in Q),4),sum(q['e'][n][0]<q['e']['seasonal_naive'][0] for q in Q),None if Q[0]['e'][n][1] is None else round(sum(q['e'][n][1] for q in Q)/sum(q['n'] for q in Q),3),len(Q)] for n in Q[0]['e']}
(R/'v6/fuentes/vigor_parques.json').write_text(json.dumps({'s':s,'t':T,'f':FU,'sin_vista':HU,'pruebas':len(Q)},separators=(',',':'))); print(len(Q),s); print({i:{n:round(st.mean(q['e'][n][0] for q in v),4) for n in s} for i,v in T.items()}); print(FU)
