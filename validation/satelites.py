"""Elementos orbitales recientes (CelesTrak GP) de los satélites que observan los territorios. Mismas columnas que DeltaX-Satellite/orbital/data/catalog.json."""
import datetime,json,sys,time
import requests
ID=json.load(open('validation/satelites_ids.json'))
F=('NORAD_CAT_ID','OBJECT_NAME',None,'EPOCH','MEAN_MOTION','ECCENTRICITY','INCLINATION','RA_OF_ASC_NODE','ARG_OF_PERICENTER','MEAN_ANOMALY','BSTAR','MEAN_MOTION_DOT','MEAN_MOTION_DDOT')
o=[]
for i in ID:
    r=requests.get('https://celestrak.org/NORAD/elements/gp.php',params={'CATNR':i,'FORMAT':'json'},timeout=60,headers={'User-Agent':'DeltaX research'})
    try:q=r.json()[0]
    except Exception:print('sin datos',i,r.status_code,r.text[:80]);continue
    o.append([(q[k] if k else '') for k in F]);print(q['OBJECT_NAME'],q['EPOCH']);time.sleep(2)
if len(o)<.8*len(ID):raise SystemExit('catálogo incompleto')
json.dump({'fetchedAt':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),'source':'CelesTrak GP','count':len(o),'rows':o},open(sys.argv[1],'w'),separators=(',',':'))
