"""Moirai 2.0 small (Salesforce, CC BY-NC 4.0) en las mismas pruebas de vigor de vigor_84.py y vigor_parques.py: mismas series, mismos cortes, misma calificación. Lector y revisión de DeltaX-AI sin cambios.
Necesita un entorno con uni2ts (pandas < 3). Uso: HF_HOME=... vigor_moirai.py -> fuentes/vigor_moirai.json"""
import json,statistics as st,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(R/'repos/_contenido/DeltaX-AI'))
from models.forecasting.moirai import moirai_forecast
J=lambda f:json.loads((R/'v6/fuentes'/f).read_text()); X=J('x.json')['s2']; M=X['m']; FIN=M.index('2026-11')+1; H=6; A=J('vigor_84.json'); B=J('vigor_parques.json'); ini=M[0]
def llena(w,pasado):
    o=[]
    for k,z in enumerate(w):
        if z is None: q=[v for j,v in enumerate(w) if j%12==k%12 and v is not None]; z=st.mean(q) if q else st.mean(v for v in w if v is not None)
        o.append(round(z,4))
    return o
t,f={},{}
for i in [*A['t'],*B['t']]:
    w=X['v']['NDVI'][i][:FIN]; pq=i in B['t']; s=None if pq else llena(w,0); t[i]=[]
    for k in range(6 if pq else 3):
        c=len(w)-H*(k+1); a=llena(w[:c],1) if pq else s[:c]; y=w[c:c+H]; o=moirai_forecast(a,H,start=ini,local_files_only=True); V=[j for j,v in enumerate(y) if v is not None]
        t[i].append([round(st.mean(abs(o['point'][j]-y[j]) for j in V),4),round(st.mean(o['point'][j]-y[j] for j in V),4),sum(o['quantiles'][j][0]<=y[j]<=o['quantiles'][j][2] for j in V),len(V)])
        assert ((B if pq else A)['t'][i][k]['p'])==[M[c],M[c+H-1]]
    f[i]=[round(float(v),4) for v in moirai_forecast(llena(w,0),H,start=ini,local_files_only=True)['point']]; print(i,t[i],flush=True)
def res(D,ponderada):
    Q=[(q,D['t'][i][k]) for i in D['t'] for k,q in enumerate(t[i])]; n=sum(q[3] for q,_ in Q); p=lambda j:sum(q[j]*(q[3] if ponderada else 1) for q,_ in Q)/(n if ponderada else len(Q))
    return [round(p(0),5),round(p(1),4),sum(q[0]<d['e']['seasonal_naive'][0] for q,d in Q),round(sum(q[2] for q,_ in Q)/n,3),len(Q)]
o={'modelo':'Moirai 2.0 small','licencia':'CC BY-NC 4.0','s84':res(A,0),'sp':res(B,1),'t':t,'f':f}; (R/'v6/fuentes/vigor_moirai.json').write_text(json.dumps(o,separators=(',',':'))); print(o['s84'],o['sp'])
