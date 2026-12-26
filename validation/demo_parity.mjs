import fs from 'node:fs/promises';
import path from 'node:path';
const root=process.cwd();
const {makeEngine,FIN,SOIL,METEO,MASTER,STOCK,countries}=await import('file://'+root+'/demo-engine.mjs');
const map={[MASTER]:'_source/master.json',[SOIL]:'_source/soilgrids.json',[METEO]:'_source/meteo.json',[STOCK]:'_source/stock-index.json',[FIN+'mida-cost-reference.json']:'../financial-source/docs/data/mida-cost-reference.json',[FIN+'faostat-crops/index.json']:'_source/faostat-index.json',[FIN+'faostat-producer-prices/index.json']:'_source/producer-index.json'};
for(const c of Object.keys(countries)){map[FIN+'faostat-crops/'+c+'.json']='_source/faostat-'+c+'.json';map[FIN+'faostat-producer-prices/'+c+'.json']='_source/producer-'+c+'.json'}
const get=async u=>JSON.parse(await fs.readFile(map[u]||u,'utf8'));
const calculate=makeEngine(get);
const {rows}=await get('validation/impact_demo_20261226.json');
let agreed=0;
for(const r of rows){
 const a=r.inputs,op=r.operation,v=op==='yield_risk'?{crop:a[0],country:a[1]}:op==='cost'?{area:a[0],crop:a[1],country:'591'}:op==='soil_water'?{area:a[0],territory:a[1]}:op==='weather_vpd'?{territory:a[0]}:{area:a[0],nitrogen:a[1]};
 try{
  const got=await calculate(op,v);
  if(r.status!=='executed')throw Error('Unexpected success');
  for(const k of ['value','minimum','maximum'])if(k in r.result&&Math.abs(got[k]-r.result[k])>Math.max(1e-8,Math.abs(r.result[k])*1e-10))throw Error(k+': '+got[k]+' != '+r.result[k]);
  if(got.unit!==r.result.unit)throw Error('unit mismatch');
  agreed++;
 }catch(e){if(r.status!=='unavailable')throw e;agreed++}
}
console.log(agreed+'/'+rows.length,'real reference results agree between browser and Python');
console.log(await calculate('production_forecast',{area:500,crop:'café',country:'222'}));
console.log(await calculate('producer_revenue',{area:500,crop:'café',country:'222'}));
