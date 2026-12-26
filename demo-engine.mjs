// Live shared reference readers; only the cached model result is read locally.
export const ROOT='https://raw.githubusercontent.com/CarlosVargasM/';
export const FIN=ROOT+'DeltaX-FinancialIntelligence/main/docs/data/';
export const MASTER=ROOT+'DeltaX-MRV/main/engine/DeltaX-Master-Cooperatives.json';
export const SOIL=ROOT+'DeltaX-EarthEngine/main/data/soilgrids/territories.json';
export const STOCK=ROOT+'DeltaX-EarthEngine/main/site/territorial-stock/index.json';
export const METEO=ROOT+'DeltaX-Meteorology/main/data/meteorology.json';
export const countries={'222':'El Salvador','604':'Perú','214':'República Dominicana','591':'Panamá'};
const iso={'222':'SV','604':'PE','214':'DO','591':'PA'};
const crops={'cafe':'Coffee, green','cacao':'Cocoa beans','maiz':'Maize (corn)','banana':'Bananas','banano':'Bananas','platano':'Plantains and cooking bananas','arroz':'Rice','frijol seco':'Beans, dry','trigo':'Wheat','papa':'Potatoes'};
const norm=v=>String(v).normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim().toLowerCase().replace(/\s+/g,' ');
const fail=(message='No hay una referencia compatible para esta consulta.')=>{throw new Error(message)};
const num=v=>v===null||v===undefined||v===''||!Number.isFinite(Number(v))||Number(v)<0?fail('Ingresa un número válido.'):Number(v);
const mean=a=>a.reduce((s,v)=>s+v,0)/a.length;
const out=(metric,value,unit)=>({metric,value,unit});
const range=(metric,values,unit)=>({metric,minimum:Math.min(...values),maximum:Math.max(...values),unit});
export const operations={
 production:['Producción estimada','crop'], production_forecast:['Producción 2027','crop'], production_bands:['Banda histórica de producción','crop'],
 producer_revenue:['Ingreso bruto estimado','crop'], cost:['Costo de cultivo','crop'], yield_risk:['Variabilidad del rendimiento','risk'],
 vegetation:['Vegetación','territory'], biomass:['Biomasa almacenada','territory'], soil_water:['Agua disponible del suelo','areaTerritory'],
 soil:['pH del suelo','territory'], weather_vpd:['Demanda atmosférica (DPV)','territory'], nitrogen_emissions:['Emisiones por fertilización','nitrogen']
};
export function makeEngine(getJSON){
 const cache=new Map();
 const get=async url=>{
  if(!cache.has(url))cache.set(url,Promise.resolve().then(()=>getJSON(url)).catch(e=>{cache.delete(url);throw e}));
  return cache.get(url);
 };
 async function cropSeries(country,crop){
  const base=FIN+'faostat-crops/',index=await get(base+'index.json');
  const meta=index.countries[country];if(!meta||meta.file!==country+'.json')fail();
  const data=await get(base+meta.file);
  if(data.schema!=='deltax.faostat-crops/1'||data.area_m49!==country||data.source_sha256!==index.source_sha256)fail();
  const goal=norm(crops[norm(crop)]||crop);
  const matched=Object.entries(data.items).filter(([k,r])=>k===crop||norm(r.name)===goal);
  if(matched.length!==1)fail();
  const [item,row]=matched[0], years=new Map();
  for(const r of row.observations){
   const a=num(r.harvested_area_ha);if(!a||years.has(r.year))fail();
   years.set(r.year,num(r.production_t)/a);
  }
  if(!years.size)fail();return {item,years,ordered:[...years.keys()].sort((a,b)=>a-b)};
 }
 async function soilRow(territory){
  const data=await get(SOIL);if(data.schema!==1||data.source!=='ISRIC SoilGrids 2.0')fail();
  const r=data.territories.find(r=>r.id===territory);if(!r)fail();
  return {r,data};
 }
 return async function calculate(op,{area,crop,country,territory,nitrogen}){
  if(op==='nitrogen_emissions')return out('Emisiones directas estimadas por fertilización nitrogenada',num(area)*num(nitrogen)*.01*44/28*273/1000,'tCO₂e');
  if(op==='production_forecast'){
   const data=await get('validation/automatic_production_forecast_20261226.json');
   const cropName=norm(crop)==='banana'?'banano':norm(crop);
   const r=data.results.find(r=>r.country===countries[country]&&norm(r.crop)===cropName&&r.model==='Chronos 3 tiny'&&r.status==='executed');
   if(!r)fail('No hay pronóstico 2027 publicado para esa combinación.');
   return out('Producción pronosticada con referencia nacional · 2027',num(area)*num(r.result.value)/num(r.area_ha),'t');
  }
  if(op==='cost'){
   const d=await get(FIN+'mida-cost-reference.json');
   if(d.schema!=='deltax.mida-cost-reference/1'||d.country_m49!==country)fail('No hay referencia de costos para este país.');
   const rows=d.rows.filter(r=>norm(r.crop)===norm(crop));if(!rows.length)fail();
   if(new Set(rows.map(r=>r.basis+'|'+r.period)).size!==1)fail();
   const label='Costo normativo · '+(rows[0].basis==='establishment_years'?'primer año':'ciclo de cultivo')+' · '+rows[0].period;
   const values=rows.map(r=>num(area)*num(r.cost_pab_ha_by_year[0]));
   return values.length===1?out(label,values[0],d.currency):range(label,values,d.currency);
  }
  if(['production','production_bands','producer_revenue','yield_risk'].includes(op)){
   const {item,years,ordered}=await cropSeries(country,crop),last=ordered.at(-1),subset=ordered.slice(-5),rates=subset.map(y=>years.get(y));
   if(op==='yield_risk'){
    const avg=mean(rates);if(rates.length<2||avg<=0)fail();
    return out('Variabilidad histórica del rendimiento nacional · '+subset[0]+'–'+last,Math.sqrt(mean(rates.map(v=>(v-avg)**2)))/avg*100,'%');
   }
   if(op==='production_bands')return range('Banda histórica de producción · '+subset[0]+'–'+last,rates.map(v=>v*num(area)),'t');
   if(op==='production')return out('Producción estimada con referencia nacional · '+last,num(area)*years.get(last),'t');
   const base=FIN+'faostat-producer-prices/',index=await get(base+'index.json'),meta=index.countries[country];
   if(!meta||meta.file!==country+'.json')fail();
   const p=await get(base+meta.file);
   if(p.schema!=='deltax.faostat-producer-prices/1'||p.area_m49!==country||p.source_sha256!==index.source_sha256)fail();
   const prices=(p.items[item]?.['5532']||[]).filter(r=>r.currency==='USD'&&years.has(r.year)).sort((a,b)=>a.year-b.year);
   if(!prices.length)fail('No hay datos de producción y precio del mismo año.');
   const r=prices.at(-1);return out('Ingreso bruto estimado con referencia nacional · '+r.year,num(area)*years.get(r.year)*num(r.value),'USD');
  }
  if(op==='vegetation'||op==='biomass'){
   const row=(await get(STOCK)).find(r=>r.id===territory)?.latest;if(!row||row.partial||row.ndvi_mean==null||row.biomass_t_ha==null)fail();
   return op==='vegetation'?out('Índice de vegetación · '+row.month,Number(row.ndvi_mean),'NDVI'):out('Biomasa almacenada estimada · '+row.month,num(row.biomass_t_ha),'t/ha');
  }
  const {r,data}=await soilRow(territory);
  if(op==='weather_vpd'){
   if(r.latitude==null||r.longitude==null)fail();
   const weather=await get(METEO),pairs=new Map();
   for(const x of weather.observations){
    if(x.country!==r.country||x.kind!=='station'||x.unit!=='°C'||x.lat==null||x.lon==null)continue;
    if(!['Temperatura / Temperature','Punto de rocío / Dew point'].includes(x.variable))continue;
    const key=JSON.stringify([x.site,x.source,x.time,x.lat,x.lon,x.report_id]);
    if(!pairs.has(key))pairs.set(key,{site:x.site,time:x.time,lat:x.lat,lon:x.lon});
    pairs.get(key)[x.variable]=x.value;
   }
   const rad=x=>x*Math.PI/180,es=x=>.6108*Math.exp(17.27*x/(x+237.3)),valid=[];
   for(const x of pairs.values()){
    const t=x['Temperatura / Temperature'],d=x['Punto de rocío / Dew point'];
    if(t==null||d==null||!(t>-100&&t<100&&d>-100&&d<=t))continue;
    const z=Math.sin(rad(x.lat-r.latitude)/2)**2+Math.cos(rad(r.latitude))*Math.cos(rad(x.lat))*Math.sin(rad(x.lon-r.longitude)/2)**2;
    valid.push({...x,dist:6371*2*Math.asin(Math.sqrt(Math.min(1,Math.max(0,z)))),value:es(t)-es(d)});
   }
   valid.sort((a,b)=>a.dist-b.dist||b.time.localeCompare(a.time));if(!valid.length)fail();
   const v=valid[0];return out('Déficit de presión de vapor · '+v.site+' · '+v.time,v.value,'kPa');
  }
  if(r.status!=='available')fail('No hay referencia de suelo para este territorio.');
  if(op==='soil')return out('pH del suelo · 0–5 cm, punto de referencia',num(r.values.phh2o[data.depths_cm.indexOf('0-5')][0]),'pH');
  if(op==='soil_water'){
   let mm=0;
   for(const [layer,thickness] of [['0-5',50],['5-15',100],['15-30',150]]){
    const i=data.depths_cm.indexOf(layer),s=num(r.values.sand[i][0])/100,c=num(r.values.clay[i][0])/100,o=num(r.values.soc[i][0])*.1724;
    if(s>1||c>1||s+c>1.001||o>100)fail();
    let wp=-.024*s+.487*c+.006*o+.005*s*o-.013*c*o+.068*s*c+.031;
    wp+=.14*wp-.02;
    let fc=-.251*s+.195*c+.011*o+.006*s*o-.027*c*o+.452*s*c+.299;
    fc+=1.283*fc**2-.374*fc-.015;
    if(!(0<=wp&&wp<=fc&&fc<=1))fail();mm+=(fc-wp)*thickness;
   }
   return out('Capacidad estimada de agua disponible · 0–30 cm, punto de referencia',num(area)*mm*10,'m³');
  }
  fail('Calculadora desconocida.');
 };
}
