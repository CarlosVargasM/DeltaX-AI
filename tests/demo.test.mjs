import test from 'node:test';
import assert from 'node:assert/strict';
import {makeEngine,FIN,SOIL,METEO,operations} from '../demo-engine.mjs';
const crop={schema:'deltax.faostat-crops/1',source_sha256:'a',area_m49:'222',items:{'656':{name:'Coffee, green',observations:[{year:2023,production_t:20,harvested_area_ha:100},{year:2024,production_t:30,harvested_area_ha:100}]}}};
const cost={schema:'deltax.mida-cost-reference/1',country_m49:'591',currency:'PAB',rows:[{crop:'café',basis:'establishment_years',period:'2026-2027',cost_pab_ha_by_year:[100,1]},{crop:'café',basis:'establishment_years',period:'2026-2027',cost_pab_ha_by_year:[200,2]}]};
const layer=v=>[[v],[v],[v]];
const soil={schema:1,source:'ISRIC SoilGrids 2.0',depths_cm:['0-5','5-15','15-30'],territories:[{id:'T',country:'SV',status:'available',latitude:13,longitude:-89,values:{sand:layer(40),clay:layer(20),soc:layer(20),phh2o:layer(6)}}]};
const fixture={
 [FIN+'faostat-crops/index.json']:{countries:{'222':{file:'222.json'}},source_sha256:'a'},
 [FIN+'faostat-crops/222.json']:crop,
 [FIN+'mida-cost-reference.json']:cost,[SOIL]:soil,
 [METEO]:{observations:[{country:'SV',kind:'station',unit:'°C',lat:13,lon:-89,site:'A',source:'NOAA',time:'2026-12-26T12:00Z',variable:'Temperatura / Temperature',value:25},{country:'SV',kind:'station',unit:'°C',lat:13,lon:-89,site:'A',source:'NOAA',time:'2026-12-26T12:00Z',variable:'Punto de rocío / Dew point',value:25}]}
};
const calc=makeEngine(async url=>{assert.ok(fixture[url],url);return fixture[url]});
test('12 independent calculator interfaces',()=>assert.equal(Object.keys(operations).length,12));
test('production and variability',async()=>{
 assert.equal((await calc('production',{area:500,crop:'café',country:'222'})).value,150);
 assert.ok(Math.abs((await calc('yield_risk',{crop:'café',country:'222'})).value-20)<1e-9);
});
test('cost first-year range, no cross-country substitution',async()=>{
 const r=await calc('cost',{area:5,crop:'café',country:'591'});assert.deepEqual([r.minimum,r.maximum],[500,1000]);
 await assert.rejects(calc('cost',{area:5,crop:'café',country:'222'}));
});
test('water and VPD and partial emissions',async()=>{
 assert.ok((await calc('soil_water',{area:1,territory:'T'})).value>0);
 assert.equal((await calc('weather_vpd',{territory:'T'})).value,0);
 assert.ok(Math.abs((await calc('nitrogen_emissions',{area:10,nitrogen:100})).value-4.29)<1e-9);
});
