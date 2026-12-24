export const flags={A:'Excellent',B:'Very good',C:'Good',D:'Acceptable',E:'Use with caution',F:'Too unreliable to publish'}
export const num=n=>n==null?'—':n.toLocaleString('en-CA')
export const pct=n=>n==null?'—':n.toFixed(1)+'%'
export const value=(r,kind)=>kind==='percent'?pct(r.pct):num(r.count)
export const quality=(r,kind)=>kind==='percent'?r.pflag:r.cflag
export function series(edition,area,group,level){
 const index=edition.levels.indexOf(level)
 const records=edition.cells.filter(row=>row[3]===index).map(([year,g,f,l,pct,pflag,pvector,count,cflag,cvector])=>
   ({year,area:edition.geos[g],group:edition.groups[f],level,pct,pflag,pvector,count,cflag,cvector}))
 return {records,trend:records.filter(r=>r.area===area&&r.group===group)}
}
export function difference(row,other,kind){
 if(kind==='percent'){
   if(row.pct==null||other.pct==null)return null
   return Math.round(10*(row.pct-other.pct))/10
 }
 return row.count==null||other.count==null?null:row.count-other.count
}
export function csv(records){
 const fields=['year','area','group','level','pct','pflag','pvector','count','cflag','cvector']
 const quote=v=>'"'+String(v??'').replace(/^[=+@]/,"'$&").replaceAll('"','""')+'"'
 return [fields.join(','),...records.map(r=>fields.map(k=>quote(r[k])).join(','))].join('\r\n')
}
