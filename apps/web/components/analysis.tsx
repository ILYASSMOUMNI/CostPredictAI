'use client';
import {useState} from 'react';
import {Area,ComposedChart,CartesianGrid,Line,ResponsiveContainer,Tooltip,XAxis,YAxis,Legend} from 'recharts';
import {Activity,CalendarDays,TrendingUp} from 'lucide-react';
import {useData,Failure,Loading,Empty,formatter,Table} from './data';
import {sortedHistory,growth} from '@/lib/analytics.mjs';
export type Observation={month:string;value:number;sector:string};
const historyPath=(sector:string)=>'indices/history?sector='+encodeURIComponent(sector)+'&limit=500';
export function Sector({sectors,value,onChange,label='Secteur'}:{sectors:string[];value:string;onChange:(v:string)=>void;label?:string}){
 return <label className="sector">{label}<select value={value} onChange={e=>onChange(e.target.value)}>{sectors.map(s=><option key={s}>{s}</option>)}</select></label>
}
export function Analysis({view,sectors}:{view:string;sectors:string[]}) {
 const [chosen,setChosen]=useState(''),[second,setSecond]=useState(''),[period,setPeriod]=useState(36);
 const sector=chosen||sectors.find(s=>s.toLowerCase().includes('manufact'))||sectors[0]||'';
 const other=second||sectors.find(s=>s!==sector)||'';
 const q=useData<Observation[]>(historyPath(sector),!!sector);
 const compare=view==='comparaison';
 const q2=useData<Observation[]>(historyPath(other),compare&&!!other);
 const rows:Observation[]=sortedHistory(q.data||[]),last=rows.at(-1);
 const mom=growth(rows,1),yoy=growth(rows,12);
 const secondRows=new Map((q2.data||[]).map(r=>[r.month.slice(0,7),r.value]));
 const series=rows.slice(-period).map(r=>({...r,month:r.month.slice(0,7),comparison:secondRows.get(r.month.slice(0,7))}));
 const risk=mom===null?null:Math.abs(mom)>=3?'élevée':Math.abs(mom)>=1?'modérée':'faible';
 return <><div className="toolbar"><Sector sectors={sectors} value={sector} onChange={setChosen}/>{compare&&<Sector label="Comparer avec" sectors={sectors} value={other} onChange={setSecond}/>}</div>
 {q.isLoading?<Loading/>:q.error?<Failure error={q.error} retry={()=>q.refetch()}/>:!last?<Empty/>:<>
 <div className="kpis">{[[Activity,'Dernier indice',formatter(last.value),'Base 100 en 2018'],[TrendingUp,'Variation mensuelle',mom===null?'—':formatter(mom)+' %','Par rapport au mois précédent'],[CalendarDays,'Variation annuelle',yoy===null?'—':formatter(yoy)+' %','Par rapport au même mois N−1']].map(([Icon,title,value,detail])=>{const Glyph=Icon as typeof Activity;return <article className="kpi" key={String(title)}><div><span>{String(title)}</span><Glyph size={18}/></div><strong>{String(value)}</strong><small>{String(detail)}</small></article>})}</div>
 {(view==='risques'||view==='recommandations')&&<section className="card"><h2>{view==='risques'?'Amplitude de la dernière variation':'Décision à examiner'}</h2><p>{risk?<span className={'risk risk-'+risk}>Variation {risk}</span>:'Historique insuffisant'}</p><p>{view==='risques'?'Seuils de lecture en valeur absolue : modérée à partir de 1 %, élevée à partir de 3 % par mois.':mom===null?'Une observation supplémentaire est nécessaire.':mom>=1?'Sollicitez des devis actualisés et simulez une hausse avant de renouveler vos commandes.':mom<=-1?'Examinez les conditions de renouvellement avec vos fournisseurs à partir de devis récents.':'Maintenez votre suivi mensuel et vérifiez les évolutions propres à vos contrats.'}</p><small>Cette lecture repose sur l’indice sectoriel. Les prix fournisseurs et les économies réalisées dépendent des contrats.</small></section>}
 <section className="card chartCard"><div className="sectionHead"><div><div className="eyebrow">HCP · INDICE DES PRIX À LA PRODUCTION</div><h2>{compare?'Comparaison des secteurs':'Évolution de l’indice'}</h2></div><select aria-label="Période du graphique" value={period} onChange={e=>setPeriod(Number(e.target.value))}><option value={12}>12 mois</option><option value={36}>36 mois</option><option value={1200}>Tout l’historique</option></select></div>
 {q2.error&&compare&&<Failure error={q2.error}/>}<div className="chart" role="img" aria-label={'Évolution mensuelle de '+sector}><ResponsiveContainer width="100%" height="100%"><ComposedChart data={series} margin={{top:12,right:18,left:-18,bottom:4}}><defs><linearGradient id="volume" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#16a782" stopOpacity={0.24}/><stop offset="100%" stopColor="#16a782" stopOpacity={0}/></linearGradient></defs><CartesianGrid strokeDasharray="4 5" vertical={false} stroke="var(--line)"/><XAxis dataKey="month" minTickGap={30} tickLine={false} axisLine={false} fontSize={12}/><YAxis domain={['auto','auto']} tickLine={false} axisLine={false} fontSize={12}/><Tooltip contentStyle={{background:'var(--surface)',borderColor:'var(--line)'}}/><Area name={sector} dataKey="value" stroke="#078667" strokeWidth={3} fill="url(#volume)" isAnimationActive={false}/>{compare&&<Line name={other} dataKey="comparison" stroke="#b57727" dot={false} strokeWidth={2}/>} {compare&&<Legend/>}</ComposedChart></ResponsiveContainer></div><footer>Source HCP · Dernière observation {last.month.slice(0,7)}</footer></section>
 <section className="card"><h2>Observations mensuelles</h2><Table rows={[...rows].reverse()} exportName="indices-production"/></section></>}</>
}
