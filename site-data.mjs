// Pure functions of the page, tested with Node.
export const ranking=summary=>Object.entries(summary).filter(([,s])=>Number.isFinite(s.mean_mae)).map(([name,s])=>({name,mae:s.mean_mae,bias:s.mean_bias,better:s.better_than_seasonal_naive,cases:s.executed,interval:s.interval_80_coverage??null})).sort((a,b)=>a.mae-b.mae);
export const catalog=(entries,domain='',state='')=>entries.map(e=>({...e,executed:!/^(not_run)$/.test(e.validation_status)})).filter(e=>(!domain||e.domain===domain)&&(!state||e.executed===(state==='run')));
// The forecast starts at the last observed value so that the lines join; missing months stay empty.
export function series(record){
  const history=record.history,names=Object.keys(record.forecast),future=[...new Set(names.flatMap(n=>Object.keys(record.forecast[n])))].sort(),months=[...history.map(h=>h[0]),...future],last=history.length-1;
  return {months,future,observed:[...history.map(h=>h[1]),...future.map(()=>null)],models:names.map(name=>({name,values:months.map((m,i)=>i===last?history[last][1]:record.forecast[name][m]??null)}))};
}
