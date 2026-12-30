"""Lluvia, temperatura, agua del suelo y Dióxido de Carbono absorbido, por día y mes, con proyección mensual 2027.
CO2: misma ecuación y parámetros de DeltaX-MRV/engine/daily_gpp.py (VPM: EVI, NDMI, temperatura y luz). Absorción bruta, no captura neta ni crédito.
Diferencia: usa la media mensual por territorio de DeltaX-MRV/data/history, interpolada por día, en lugar de cada escena por celda."""
import calendar,datetime,importlib.util,json,sys,time,types
from collections import defaultdict
from datetime import date,timedelta
import requests
from models.forecasting.external import chronos3_forecast,timesfm_forecast
RAW='https://raw.githubusercontent.com/CarlosVargasM/DeltaX-MRV/main/'
M={'Chronos 3 tiny':chronos3_forecast,'TimesFM 2.5':timesfm_forecast}
PARAMS={'C3':(.42,-2.5,23.4,44.6),'C4':(.63,7.5,31.3,43.7)}; MAXGAP=100
def baja(u,**k):
    for w in(5,20,60,0):
        r=requests.get(u,timeout=240,**k)
        if r.status_code==200 or not w:r.raise_for_status();return r
        time.sleep(w)
# Se ejecuta la función original del motor, no una copia
src=baja(RAW+'engine/daily_gpp.py').text; ini=src.index('def gpp('); fin=src.index('def climate('); ns={}; exec(src[ini:fin],ns); gpp=ns['gpp']
assert 'PARAMS={"C3":(.42,-2.5,23.4,44.6),"C4":(.63,7.5,31.3,43.7)}' in src
et=lambda i:f'{i//12:04d}-{i%12+1:02d}'; ix=lambda s:int(s[:4])*12+int(s[5:7])-1
def power(lat,lon,var,a,b):
    j=baja('https://power.larc.nasa.gov/api/temporal/daily/point',params={'parameters':','.join(var),'community':'AG','latitude':lat,'longitude':lon,'start':a,'end':b,'format':'JSON','time-standard':'LST'}).json()
    u={k:v['units'] for k,v in j['parameters'].items()}; return {k:{date(int(d[:4]),int(d[4:6]),int(d[6:])):float(x) for d,x in v.items() if x>-90} for k,v in j['properties']['parameter'].items()},u
def mensual(s,suma):
    g=defaultdict(list)
    for d,x in s.items():g[d.isoformat()[:7]].append(x)
    return {m:(sum(v) if suma else sum(v)/len(v)) for m,v in sorted(g.items()) if len(v)>=calendar.monthrange(int(m[:4]),int(m[5:]))[1]-(0 if suma else 3)}
def cola(s):
    k=sorted(s); i=len(k)-1
    while i and ix(k[i])-ix(k[i-1])==1:i-=1
    return k[i:],[s[x] for x in k[i:]]
def proyecta(s,valida=True,piso=0):
    k,v=cola(s); u=ix(k[-1]); h=2027*12+11-u; o={'last':k[-1],'models':{}}
    for m,f in M.items():
        p=f(v,h); o['models'][m]={et(u+1+i):round(max(piso,x),3) for i,x in enumerate(p['point'])}
        if m=='Chronos 3 tiny':o['p10_p90']={et(u+1+i):[round(max(piso,q[0]),3),round(max(piso,q[-1]),3)] for i,q in enumerate(p['quantiles'])}
        if valida:
            e=[];c=[]
            for t in range(1,4):
                q=len(v)-12*t; nor=defaultdict(list)
                for a,b in zip(k[:q],v[:q]):nor[a[5:]].append(b)
                for a,b,r in zip(k[q:q+12],f(v[:q],12)['point'],v[q:q+12]):e.append(abs(b-r));c.append(abs(sum(nor[a[5:]])/len(nor[a[5:]])-r))
            o.setdefault('mae',{})[m]=round(sum(e)/len(e),3); o['mae_normal']=round(sum(c)/len(c),3)
    return o
def main(salida):
    hoy=date.today(); G=baja(RAW+'engine/DeltaX-Master-Geometries.json').json(); C=baja(RAW+'engine/DeltaX-Master-Cooperatives.json').json(); H={}
    for x in C:H[x['id']]=baja(RAW+f"data/history/{x['id']}.json").json()
    def centro(i):
        import h3
        w=sum(sum(r['area_ha'] for r in c) for c in H[i]['cells'].values()); la=lo=0
        for c,r in H[i]['cells'].items():
            a,b=h3.cell_to_latlng(c); s=sum(q['area_ha'] for q in r); la+=a*s;lo+=b*s
        return la/w,lo/w
    celda={i:(round(centro(i)[0]/.5)*.5,round(centro(i)[1]/.625)*.625) for i in H}
    out={'schema':'deltax.climate-co2/1','generated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),'source':'NASA POWER (diario) y Sentinel-2 de DeltaX-MRV','method':'DeltaX-MRV/engine/daily_gpp.py','co2_scope':'absorción bruta de las plantas; no es captura neta ni crédito','cells':{},'territories':{}}
    PAR={}
    for g in sorted(set(celda.values())):
        k=f'{g[0]},{g[1]}'; W,U=power(*g,['T2M','T2M_MAX','T2M_MIN','PRECTOTCORR','RH2M','GWETROOT'],'19910101',hoy.strftime('%Y%m%d')); P,UP=power(*g,['ALLSKY_SFC_PAR_TOT','ALLSKY_SFC_SW_DWN'],'20220501',hoy.strftime('%Y%m%d'))
        u=UP['ALLSKY_SFC_PAR_TOT'].lower().replace(' ',''); fa=1 if 'mj' in u else 3.6 if 'kw' in u and 'hr' in u else .0864
        par0={d:x*fa for d,x in P['ALLSKY_SFC_PAR_TOT'].items()}; sw=P['ALLSKY_SFC_SW_DWN']; us=UP['ALLSKY_SFC_SW_DWN'].lower(); fs=1 if 'mj' in us else 3.6
        co=[d for d in par0 if d in sw]; ra=sum(par0[d] for d in co)/sum(sw[d]*fs for d in co); ult_par=max(par0)      # días recientes: radiación solar de la misma fuente × proporción observada
        for d,x in sw.items():
            if d>ult_par:par0[d]=x*fs*ra
        PAR[g]=(par0,W['T2M']); c={'units':U,'par_observed_to':ult_par.isoformat(),'par_ratio':round(ra,4),'light_to':max(par0).isoformat()}; print('luz',ult_par,max(par0),round(ra,3))
        for n,v,s in(('rain_mm','PRECTOTCORR',True),('temp_c','T2M',False),('soil_water','GWETROOT',False)):
            m=mensual(W[v],s); nor=defaultdict(list)
            for a,b in m.items():
                if '1991'<=a[:4]<='2020':nor[a[5:]].append(b)
            c[n]={'monthly':{a:round(b,3) for a,b in m.items() if a>='2020'},'normal_1991_2020':{a:round(sum(b)/len(b),3) for a,b in sorted(nor.items())},'min_max':{a:[round(min(b),3),round(max(b),3)] for a,b in sorted(nor.items())},'forecast':proyecta(m)}
        c['daily']={'rain_mm':{d.isoformat():round(x,1) for d,x in sorted(W['PRECTOTCORR'].items()) if (hoy-d).days<=370},'tmax':{d.isoformat():round(x,1) for d,x in sorted(W['T2M_MAX'].items()) if (hoy-d).days<=60},'tmin':{d.isoformat():round(x,1) for d,x in sorted(W['T2M_MIN'].items()) if (hoy-d).days<=60}}
        out['cells'][k]=c; r=c['rain_mm']['forecast']; print('CELDA',k,'lluvia',r['last'],r['mae'],'normal',r['mae_normal'],'2027',round(sum(sum(r['models'][m][et(2027*12+q)] for q in range(12)) for m in M)/2),flush=True)
    for x in C:
        i=x['id']; ac=(x.get('activity') or '').lower(); tipo='C4' if ac.startswith(('caña','maíz')) else 'C3'; par,tem=PAR[celda[i]]; o=[]
        for m in H[i]['monthly']:
            e=m['totals'].get('EVI',{}).get('area_weighted_mean');l=m['totals'].get('NDMI',{}).get('area_weighted_mean')
            if m['status']=='complete' and e is not None and l is not None:o.append((date(int(m['month'][:4]),int(m['month'][5:]),15),e,l))
        ls=max(q[2] for q in o); dia={}; d=o[0][0]; j=0; ult=o[-1][0].replace(day=calendar.monthrange(o[-1][0].year,o[-1][0].month)[1])
        while d<=ult:
            while j+1<len(o) and o[j+1][0]<=d:j+=1
            a=o[j]; e,l=a[1:]
            if j+1<len(o):
                b=o[j+1]; gap=(b[0]-a[0]).days
                if gap>MAXGAP and d!=a[0]:d+=timedelta(1);continue
                t=(d-a[0]).days/gap; e=a[1]+t*(b[1]-a[1]); l=a[2]+t*(b[2]-a[2])
            if d in par and d in tem:dia[d]=gpp(e,l,ls,tem[d],par[d],PARAMS[tipo])*.01*44/12
            d+=timedelta(1)
        me=mensual(dia,True); z={'type':tipo,'cell':f'{celda[i][0]},{celda[i][1]}','unit':'t CO2/ha','monthly':{a:round(b,4) for a,b in me.items()},'daily':{d.isoformat():round(v*1000,1) for d,v in dia.items() if (ult-d).days<366}}
        k,_=cola(me)
        if len(k)>=24:z['forecast']=proyecta(me,len(k)>=48)
        out['territories'][i]=z; print(i,tipo,len(me),k[0],k[-1],'anual 12m',round(sum(list(me.values())[-12:]),1),z.get('forecast',{}).get('mae'),flush=True)
    with open(salida,'w') as f:json.dump(out,f,ensure_ascii=False,separators=(',',':'),allow_nan=False)
if __name__=='__main__':main(sys.argv[1])
