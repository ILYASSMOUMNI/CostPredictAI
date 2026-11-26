export function sortedHistory(rows) {
  return [...rows].filter(r=>Number.isFinite(r.value) && typeof r.month==='string').sort((a,b)=>a.month.localeCompare(b.month));
}
export function growth(rows,lag) {
  if(!rows.length) return null;
  const last=rows[rows.length-1], date=new Date(last.month.slice(0,7)+'-01T00:00:00Z');
  date.setUTCMonth(date.getUTCMonth()-lag);
  const prior=rows.find(row=>row.month.slice(0,7)===date.toISOString().slice(0,7));
  return prior?.value ? (last.value/prior.value-1)*100 : null;
}
export function csv(rows) {
  const keys=Array.from(new Set(rows.flatMap(row=>Object.keys(row))));
  const cell=v=>{
    let s=typeof v==='object'&&v!==null?JSON.stringify(v):String(v??'');
    if(typeof v==='string' && /^[=+@\-\t\r]/.test(s)) s="'"+s;
    return '"'+s.replaceAll('"','""')+'"';
  };
  return '\uFEFF'+[keys,...rows.map(row=>keys.map(k=>row[k]))].map(line=>line.map(cell).join(';')).join('\r\n');
}
