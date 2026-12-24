import {series,flags,value,quality,difference,num,pct,csv} from './model.mjs'
const $=id=>document.getElementById(id)
const node=(tag,text,cls)=>{
 const el=document.createElement(tag)
 if(text!==undefined)el.textContent=text
 if(cls)el.className=cls
 return el
}
const params=new URLSearchParams(location.hash.slice(1))
const keys=['area','group','compare','level','year','kind','axis','edition']
let data,config,edition,records
const options=(id,list,chosen,format=v=>v)=>{
 $(id).replaceChildren(...list.map(v=>new Option(format(v),v)))
 if(list.includes(chosen))$(id).value=chosen
 $(id).disabled=list.length===1
}
function selectEdition(init=false){
 edition=data.editions.find(d=>d.captured===$('edition').value)
 for(const [id,list] of Object.entries({area:edition.geos,group:edition.groups,compare:edition.groups,level:edition.levels,year:[...edition.years].reverse()})){
   options(id,list,init?(params.get(id)||config[id]):$(id).value)
 }
 render()
}
function card(r,kind){
 const el=node('article')
 const flag=quality(r,kind)
 const caption=kind==='percent'?num(r.count)+' people · '+r.cflag:pct(r.pct)+' · '+r.pflag
 el.append(node('b',r.group),node('strong',value(r,kind)),node('span',flag+' · '+flags[flag]),node('small',caption))
 return el
}
function bar(r,field,kind,max){
 const b=node('button',undefined,'row'),line=node('span',undefined,'track'),fill=node('i')
 fill.style.width=100*((kind==='percent'?r.pct:r.count)||0)/max+'%'
 line.append(fill)
 const flag=quality(r,kind)
 b.append(node('span',r[field]),line,node('b',value(r,kind)+' · '+flag))
 b.title=r.group+' · '+r.area+' · '+r.year+' · '+r.level+' · '+flags[flag]
 b.setAttribute('aria-pressed',r[field]===$(field).value)
 b.onclick=()=>{$(field).value=r[field];render();$('answer').scrollIntoView({block:'center'})}
 return b
}
function render(){
 const filters=Object.fromEntries(keys.map(k=>[k,$(k).value]))
 const {area,group,level,year,compare,axis,kind}=filters
 const a=series(edition,area,group,level)
 const b=series(edition,area,compare,level)
 const selected=a.trend.find(r=>r.year===year),other=b.trend.find(r=>r.year===year)
 records=a.records.filter(r=>r.area===area && [group,compare].includes(r.group))
 $('answer').replaceChildren(card(selected,kind),card(other,kind))
 const diff=difference(selected,other,kind)
 const diffText=diff==null?'Difference unavailable':(diff>0?'+':'')+(kind==='percent'?diff.toFixed(1)+' percentage points':num(diff)+' people')
 $('difference').textContent=area+' · '+year+' · '+level+' · '+diffText+' (first group minus second)'
 $('summary').textContent=area+' · '+level+' · '+(kind==='percent'?'Percentage':'People')
 const field=kind==='percent'?'pct':'count'
 const max=Math.max(1,...records.map(r=>r[field]||0))
 $('trend').replaceChildren(...a.trend.map((r,i)=>{
   const item=node('div')
   for(const row of [r,b.trend[i]])item.append(bar(row,'year',kind,max))
   return item
 }))
 const list=axis==='level'?edition.levels.map(l=>series(edition,area,group,l).trend.find(r=>r.year===year)):
   a.records.filter(r=>r.year===year && (axis==='area'?r.group===group:r.area===area))
 const bound=Math.max(1,...list.map(r=>r[field]||0))
 $('ranking').replaceChildren(...list.map(r=>bar(r,axis,kind,bound)))
 $('stamp').textContent='Statistics Canada · '+edition.years[0]+'–'+edition.years.at(-1)+' · Last checked '+data.checked_at.slice(0,10)+' · Selected vectors '+[selected,other].map(r=>kind==='percent'?r.pvector:r.cvector).join(' and ')
 history.replaceState(null,'','#'+new URLSearchParams(filters))
}
try{
 const load=async path=>{const r=await fetch(path);if(!r.ok)throw Error(path);return r.json()}
 ;[data,config]=await Promise.all([load('../data/insecurity.json'),load('./config.json')])
 options('edition',data.editions.map(e=>e.captured).reverse(),params.get('edition'),s=>s.replace('T',' ').replace('Z',''))
 for(const id of ['axis','kind'])if([...$(id).options].some(o=>o.value===params.get(id)))$(id).value=params.get(id)
 for(const key of keys)$(key).onchange=key==='edition'?()=>selectEdition():render
 $('link').onclick=async()=>{
  try{await navigator.clipboard.writeText(location.href);$('link').textContent='Copied'}
  catch{$('link').textContent='Copy address bar'}
  setTimeout(()=>$('link').textContent='Copy link',2000)
 }
 $('save').onclick=()=>{
  const link=node('a')
  link.href=URL.createObjectURL(new Blob([csv(records)],{type:'text/csv;charset=utf-8'}))
  link.download='food-insecurity-'+edition.captured.slice(0,10)+'.csv'
  link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)
 }
 selectEdition(true)
 $('loading').hidden=true;$('app').hidden=false
}catch(error){$('loading').textContent='Dataset unavailable. Reload or open the source table below.';console.error(error)}
