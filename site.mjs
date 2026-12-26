import {ranking,catalog,series} from './site-data.mjs';
const $=id=>document.getElementById(id),STOCK='https://raw.githubusercontent.com/CarlosVargasM/DeltaX-EarthEngine/main/site/territorial-stock/index.json';
const LABEL={seasonal_naive:'Mismo mes del año anterior',persistence:'Último valor'},COLORS=['#8a5a00','#1f77b4','#c23b6b','#6a4fb3'];
const f=(x,d=3)=>Number.isFinite(x)?x.toLocaleString('es-CL',{minimumFractionDigits:d,maximumFractionDigits:d}):'—';
const read=async url=>{const r=await fetch(url,{cache:'no-cache'});if(!r.ok)throw Error('HTTP '+r.status);return r.json()};
function table(node,head,rows,best=-1){
  const h=document.createElement('thead'),b=document.createElement('tbody'),tr=h.insertRow();
  head.forEach(([text,numeric])=>{const th=document.createElement('th');th.textContent=text;if(numeric)th.className='n';tr.append(th)});
  rows.forEach((row,i)=>{const line=b.insertRow();if(i===best)line.className='best';row.forEach((v,j)=>{const td=line.insertCell();if(v instanceof Node)td.append(v);else td.textContent=v;if(head[j][1])td.className='n'})});
  node.replaceChildren(h,b);
}
const link=(text,href)=>{const a=document.createElement('a');a.textContent=text;a.href=href;a.rel='noopener noreferrer';return a};
const [bench,models,next,stock]=await Promise.allSettled([read('validation/forecast_territories.json'),read('registry/models.json'),read('site-data/forecast.json'),read(STOCK)]).then(l=>l.map(r=>r.value??null));

if(bench){
  const rows=ranking(bench.summary);
  $('method').textContent='Cada modelo pronosticó '+bench.horizon_months+' meses que no había visto, en '+Object.keys(bench.territories).length+' territorios. Un error menor es mejor (NDVI, de −1 a 1). Calculado el '+bench.generated_at.slice(0,10)+'.';
  table($('ranking'),[['Modelo'],['Error medio',1],['Sesgo',1],['Mejora al año anterior',1],['Aciertos del intervalo de 80 %',1]],rows.map(r=>[LABEL[r.name]??r.name,f(r.mae),f(r.bias),r.name==='seasonal_naive'?'—':r.better+' de '+r.cases,r.interval===null?'—':f(100*r.interval,0)+' %']),0);
  const n=Object.keys(bench.excluded).length;$('excluded').textContent=n?n+' territorios no se comparan porque aún no tienen meses consecutivos suficientes.':'';
}else $('method').textContent='La comparación no está disponible.';

if(next){
  const names=new Map((stock??[]).map(t=>[t.id,t.name])),select=$('territory'),ids=Object.keys(next.territories);
  select.replaceChildren(...ids.map(id=>new Option(names.get(id)??id,id)));select.disabled=false;
  const wanted=new URLSearchParams(location.search).get('territory');if(ids.includes(wanted))select.value=wanted;
  const chart=window.echarts?.init($('chart'));if(chart)new ResizeObserver(()=>chart.resize()).observe($('chart'));
  const show=()=>{
    const s=series(next.territories[select.value]),label=m=>LABEL[m]??m;
    chart?.setOption({animation:false,color:['#12382c',...COLORS],tooltip:{trigger:'axis',valueFormatter:v=>v==null?'—':f(v)},legend:{top:0},grid:{left:52,right:16,top:46,bottom:32},xAxis:{type:'category',data:s.months},yAxis:{type:'value',name:'NDVI',scale:true},
      series:[{name:'Observado',type:'line',symbolSize:5,data:s.observed},...s.models.map(m=>({name:label(m.name),type:'line',symbolSize:5,lineStyle:{type:'dashed'},data:m.values}))]},true);
    table($('values'),[['Mes'],...s.models.map(m=>[label(m.name),1])],s.future.map(month=>[month,...s.models.map(m=>f(m.values[s.months.indexOf(month)]))]));
    $('note').textContent='Pronóstico del '+next.generated_at.slice(0,10)+'. Es una estimación: el error típico de cada modelo está en la tabla siguiente.';
  };
  select.onchange=show;show();
}else{$('territory').replaceChildren(new Option('No disponible',''));$('note').textContent='El pronóstico aún no está publicado.'}

if(models){
  const domains=[...new Set(models.entries.map(e=>e.domain))].sort();$('domain').append(...domains.map(d=>new Option(d,d)));
  const show=()=>{
    const rows=catalog(models.entries,$('domain').value,$('state').value);
    $('count').textContent=rows.length+' de '+models.entries.length+' referencias';
    table($('models'),[['Modelo'],['Área'],['Origen'],['Estado en DeltaX']],rows.map(e=>[link(e.name,e.source_url),e.domain,e.institution_hint||'—',e.executed?'Ejecutado, con evidencia':'Solo referencia, no ejecutado']));
  };
  $('domain').onchange=$('state').onchange=show;show();
}else $('count').textContent='El catálogo no está disponible.';
