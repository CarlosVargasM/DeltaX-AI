import {makeEngine,operations,countries,MASTER} from './demo-engine.mjs';
const $=id=>document.getElementById(id);
const fetchJSON=async url=>{const r=await fetch(url);if(!r.ok)throw new Error('Fuente no disponible. Intenta nuevamente.');return r.json()};
const calculate=makeEngine(fetchJSON);
const operation=$('operation'),fields=$('fields');
const options=(el,values)=>{for(const [value,text] of values){const o=document.createElement('option');o.value=value;o.textContent=text;el.append(o)}};
options(operation,Object.entries(operations).map(([k,v])=>[k,v[0]]));
let master=null,iteration=0;
function field(id,label,type,list){
 const l=document.createElement('label');l.htmlFor=id;l.textContent=label;fields.append(l);
 const el=document.createElement(type==='select'?'select':'input');el.id=id;el.name=id;el.required=true;
 if(type==='number'){el.type='number';el.min='0';el.step='any';el.placeholder='Ej. 500'}
 else if(type==='select')options(el,list);
 else {el.type='text';el.placeholder='Ej. café';el.autocomplete='off'}
 fields.append(el);return el;
}
async function render(){
 const token=++iteration;fields.replaceChildren();$('answer').textContent='—';$('metric').textContent='Ingresa los datos.';$('context').textContent='';
 const type=operations[operation.value][1];
 if(['crop','areaTerritory','nitrogen'].includes(type))field('area','Superficie (ha)','number');
 if(type==='crop'||type==='risk'){
  field('crop','Cultivo','text');
  field('country','País','select',Object.entries(countries));
 } else if(type==='nitrogen')field('nitrogen','Nitrógeno aplicado (kg N/ha)','number');
 else {
  $('submit').disabled=true;
  try{master??=await fetchJSON(MASTER);if(token!==iteration)return;field('territory','Territorio','select',master.map(r=>[r.id,r.name+' · '+r.country]));}
  catch(e){if(token===iteration)$('metric').textContent=e.message;return}
 }
 if(token===iteration)$('submit').disabled=false;
}
operation.addEventListener('change',render);
$('form').addEventListener('submit',async e=>{
 e.preventDefault();const token=++iteration,op=operation.value,values=Object.fromEntries(new FormData(e.target));
 $('submit').disabled=true;$('answer').textContent='…';$('metric').textContent='Calculando…';$('context').textContent='';
 try{
  const r=await calculate(op,values);if(token!==iteration)return;
  const fmt=v=>new Intl.NumberFormat('es-CL',{maximumFractionDigits:3}).format(v);
  const value=r.value??r.minimum;if(!Number.isFinite(value)||('maximum'in r&&!Number.isFinite(r.maximum)))throw Error('Resultado no disponible.');
  $('answer').textContent=r.value!==undefined?fmt(r.value):fmt(r.minimum)+' – '+fmt(r.maximum);
  const small=document.createElement('small');small.textContent=' '+r.unit;$('answer').append(small);$('metric').textContent=r.metric;
  $('context').textContent=op==='production_forecast'?'Pronóstico publicado, escalado a la superficie indicada.':op==='soil_water'?'Capacidad del suelo, no volumen de riego ni humedad actual.':op==='weather_vpd'?'Observación de una estación de referencia, no medición en la finca.':op==='cost'?'Referencia normativa, no presupuesto de la finca.':'';
 }catch(e){if(token===iteration){$('answer').textContent='—';$('metric').textContent=e.message}}
 finally{if(token===iteration)$('submit').disabled=false}
});
render();
