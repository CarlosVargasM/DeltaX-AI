"""Automatic reference metrics; assumptions and source details stay in audit metadata."""
from math import exp
from statistics import mean,pstdev
from integrations.agricultural import norm,number
from integrations.soilgrids import profile,SOURCE

def costs(s,area,crop,location):
    code=s.country(location)
    source=s.financial+'mida-cost-reference.json'
    data=s.json(source)
    if data['schema']!='deltax.mida-cost-reference/1' or data['country_m49']!=code:
        raise ValueError('No hay referencia de costos para este país')
    rows=[r for r in data['rows'] if norm(r['crop'])==norm(crop)]
    if not rows:raise ValueError('No hay referencia de costos para este cultivo')
    phases={(r['basis'],r['period']) for r in rows}
    if len(phases)!=1:raise ValueError('Referencias de costo no comparables')
    phase,period=next(iter(phases))
    values=[number(area)*number(r['cost_pab_ha_by_year'][0]) for r in rows]
    label='Costo normativo · primer año' if phase=='establishment_years' else 'Costo normativo · ciclo de cultivo'
    result={'metric':f'{label} · {period}','unit':data['currency']}
    if len(values)==1:result['value']=values[0]
    else:result.update(minimum=min(values),maximum=max(values))
    return result,{'source':source,'rows':rows,'artifact_sha256':data['artifact_sha256']}

def soil_water(s,area,location):
    rec=profile(s.territory(location)['id'],loader=s.raw,source=SOURCE)
    if rec['status']!='available':raise ValueError('Suelo sin referencia disponible')
    # Saxton & Rawls 2006, Table 1. S,C fractions; OM percentage (SOC g/kg * 0.1724).
    mm=0
    for layer,thickness in [('0-5',50),('5-15',100),('15-30',150)]:
        i=rec['depths_cm'].index(layer)
        props=[rec['properties'][p]['values'][i]['mean'] for p in ('sand','clay','soc')]
        if any(v is None for v in props):raise ValueError('Perfil de suelo incompleto')
        sand,clay,om=props[0]/100,props[1]/100,props[2]*.1724
        if not (0<=sand<=1 and 0<=clay<=1 and sand+clay<=1.001 and 0<=om<=100):raise ValueError('Perfil fuera de dominio físico')
        wp=-.024*sand+.487*clay+.006*om+.005*sand*om-.013*clay*om+.068*sand*clay+.031
        wp=wp+.14*wp-.02
        fc=-.251*sand+.195*clay+.011*om+.006*sand*om-.027*clay*om+.452*sand*clay+.299
        fc=fc+1.283*fc**2-.374*fc-.015
        if not 0<=wp<=fc<=1:raise ValueError('Estimación de humedad físicamente inválida')
        mm+=(fc-wp)*thickness
    return {'metric':'Capacidad estimada de agua disponible del suelo · 0–30 cm, punto de referencia','value':number(area)*mm*10,'unit':'m³'}, {'profile':rec,'method':'Saxton and Rawls (2006), DOI 10.2136/sssaj2005.0117','om_conversion':1.724,'available_water_mm':mm,'not_current_water_or_irrigation_demand':True}

def yield_risk(s,crop,location,history_years=5):
    rec=s.crop_record(crop,location)
    years=sorted(rec['annual'])
    chosen=years[-history_years:] if history_years is not None else years
    values=[rec['annual'][y]['yield_t_ha'] for y in chosen]
    avg=mean(values)
    if len(values)<2 or avg<=0:raise ValueError('Serie insuficiente para variabilidad')
    return {'metric':f'Variabilidad histórica del rendimiento nacional · {chosen[0]}–{chosen[-1]}','value':pstdev(values)/avg*100,'unit':'%'},{'crop':rec,'years':chosen,'method':'population coefficient of variation; not probability of crop loss'}

def nitrogen_emissions(area,nitrogen):
    kg=number(area)*number(nitrogen)*.01*44/28
    return {'metric':'Emisiones directas estimadas por fertilización nitrogenada','value':kg*273/1000,'unit':'tCO₂e'},{'N2O_kg':kg,'source':'IPCC 2019 Refinement Vol 4 Ch 11 Table 11.1 (aggregate EF1); AR6 WGIII Annex II Table 9','EF1':.01,'GWP100':273,'scope':'direct N₂O from supplied N only'}

def vpd_from_temperature(temp,dewpoint):
    t,d=float(temp),float(dewpoint)
    if not (-100<t<100 and -100<d<=t):raise ValueError('Temperatura o punto de rocío inválido')
    es=lambda x:.6108*exp(17.27*x/(x+237.3))
    return es(t)-es(d)

METEO='https://raw.githubusercontent.com/CarlosVargasM/DeltaX-Meteorology/main/data/meteorology.json'
def weather_vpd(s,location):
    from math import radians,sin,cos,asin,sqrt
    territory=s.territory(location)
    rec=profile(territory['id'],loader=s.raw,source=SOURCE)
    lat,lon=rec['reference']['latitude'],rec['reference']['longitude']
    if lat is None or lon is None:raise ValueError('Sin coordenada de referencia')
    data=s.json(METEO)
    pairs={}
    for r in data['observations']:
        if r['country']!=territory['country'] or r['kind']!='station' or r['unit']!='°C':continue
        if r['variable'] not in ('Temperatura / Temperature','Punto de rocío / Dew point'):continue
        if r['lat'] is None or r['lon'] is None:continue
        key=(r['site'],r['source'],r['time'],r['lat'],r['lon'],r.get('report_id'))
        pairs.setdefault(key,{})[r['variable']]=r['value']
    valid=[]
    for key,r in pairs.items():
        if len(r)!=2:continue
        try:v=vpd_from_temperature(r['Temperatura / Temperature'],r['Punto de rocío / Dew point'])
        except (ValueError,TypeError):continue
        a=sin(radians(key[3]-lat)/2)**2+cos(radians(lat))*cos(radians(key[3]))*sin(radians(key[4]-lon)/2)**2
        km=6371*2*asin(sqrt(min(1,max(0,a))))
        valid.append((km,key,v))
    if not valid:raise ValueError('Sin observación meteorológica compatible')
    distance=min(r[0] for r in valid)
    km,key,value=max((r for r in valid if r[0]==distance),key=lambda r:r[1][2])
    return {'metric':f'Déficit de presión de vapor · {key[0]} ({key[2]})','value':value,'unit':'kPa'}, {'source':METEO,'station':key,'distance_km':km,'generated_at':data['generated_at'],'method':'FAO 56 saturation vapor pressure difference; station reference not farm observation'}
