'use client';
import {useState,type FormEvent} from 'react';
import {useAction,Failure,Table,asRows,RemoteTable,formatter,Loading,Empty,useData,type Row} from './data';
import {Button} from './ui/button';
import {Sector} from './analysis';
import {useQueryClient} from '@tanstack/react-query';
import {request} from '@/lib/client';
type Kind='forecast'|'budget'|'alert'|'watch'|'import'|'promote'|'rollback';
const defs:Record<Kind,[string,string]>={forecast:['forecasts','Calculer la prévision'],budget:['budget/simulate','Simuler le budget'],alert:['alerts/rules','Créer la règle'],watch:['watchlist','Suivre le secteur'],import:['datasets/import','Importer la ressource'],promote:['mlops/promote','Promouvoir la version'],rollback:['mlops/rollback','Restaurer la version']};
export function Operation({kind,sectors=[]}:{kind:Kind;sectors?:string[]}){
 const [selected,setSelected]=useState(''),[horizon,setHorizon]=useState('1'),[result,setResult]=useState<unknown>(),[submitted,setSubmitted]=useState(false);
 const action=useAction(defs[kind][0]);
 const needsSector=['forecast','alert','watch'].includes(kind);
 const sector=selected||sectors[0]||'';
 async function submit(e:FormEvent<HTMLFormElement>) {
  e.preventDefault();setSubmitted(false);
  const form=new FormData(e.currentTarget);
  const body:Record<string,unknown>={};
  if(needsSector)body.sector=sector;
  if(kind==='forecast'||kind==='budget')body.horizon=Number(horizon);
  if(kind==='budget')for(const key of ['budget','exposure','price_change','quantity_change'])body[key]=Number(form.get(key));
  if(kind==='alert')body.threshold=Number(form.get('threshold'));
  
  if(kind==='promote'||kind==='rollback'){body.name=form.get('name');body.version=String(form.get('version'));}
  try {setResult(await action.mutateAsync(kind==='import'?form:body));setSubmitted(true);}catch{}
 }
 const row=result as Row|undefined;
 return <section className="card"><h2>{defs[kind][1]}</h2><form onSubmit={submit} className="operation">
 {needsSector&&<Sector sectors={sectors} value={sector} onChange={setSelected}/>}
 {kind==='budget'&&<><Numeric name="budget" label="Budget mensuel (MAD)" min={0.01} defaultValue={undefined}/><Numeric name="exposure" label="Exposition du secteur (%)" min={0} max={100} defaultValue={100}/><Numeric name="price_change" label="Variation des prix (%)" min={-100} defaultValue={0}/><Numeric name="quantity_change" label="Variation des quantités (%)" min={-100} defaultValue={0}/></>}
 {['forecast','budget'].includes(kind)&&<label>Horizon<select value={horizon} onChange={e=>setHorizon(e.target.value)}>{[1,3,6].map(n=><option key={n} value={n}>{n} mois</option>)}</select></label>}
 {kind==='alert'&&<Numeric name="threshold" label="Seuil de variation mensuelle (%)" min={0.01} defaultValue={1}/>}
 {kind==='import'&&<><label>Jeu officiel<select name="dataset"><option value="4167">IPP · Base 2018</option><option value="4166">IPC · Base 2017</option></select></label><label>Fichier source<input name="file" type="file" accept=".xlsx,.csv" required/></label></>}
 {(kind==='promote'||kind==='rollback')&&<><label>Nom du modèle enregistré<input name="name" required/></label><Numeric name="version" label="Version" min={1} defaultValue={undefined}/></>}
 <div><Button disabled={action.isPending||(needsSector&&!sector)}>{action.isPending?'Traitement…':defs[kind][1]}</Button></div></form>
 {action.error&&<Failure error={action.error}/>}
 {submitted&&<div role="status" className="result">{kind==='budget'&&row?<><small>Budget simulé sur la période</small><h2>{formatter(row.total)} MAD</h2><p>Écart avec le budget de référence · {formatter(row.delta)} MAD</p></>:kind==='forecast'&&row?<><small>Indice prévu · {formatter(row.target_month)}</small><h2>{formatter(row.prediction)}</h2><p>Intervalle {formatter(row.lower)} – {formatter(row.upper)} · Modèle v{formatter(row.model_version)}</p></>:<>Opération enregistrée.<Table rows={asRows(result)}/></>}</div>}
 {kind==='budget'&&<small>Les indices sectoriels servent d’approximation des coûts. Vos prix fournisseurs dépendent de vos contrats.</small>}</section>;
}
function Numeric({name,label,min,max,defaultValue}:{name:string;label:string;min:number;max?:number;defaultValue?:number}){return <label>{label}<input name={name} type="number" required step="any" min={min} max={max} defaultValue={defaultValue}/></label>}
export function Notifications({sectors}:{sectors:string[]}) {
 const alerts=useData<Row[]>('alerts'),client=useQueryClient(),[error,setError]=useState('');
 async function mark(id:unknown){try{await request('alerts/'+encodeURIComponent(String(id))+'/read','PATCH');await client.invalidateQueries({queryKey:['api','alerts']});}catch(e){setError((e as Error).message);}}
 return <><Operation kind="alert" sectors={sectors}/><section className="card"><h2>Alertes reçues</h2>{alerts.isLoading?<Loading/>:alerts.error?<Failure error={alerts.error}/>:!alerts.data?.length?<Empty/>:alerts.data.map(r=><div className="notice" key={String(r.id)}><p>{formatter(r.message||r.sector)}<small>{formatter(r.created_at)}</small></p><Button variant="secondary" disabled={Boolean(r.read||r.is_read)} onClick={()=>mark(r.id)}>{r.read||r.is_read?'Lue':'Marquer comme lue'}</Button></div>)}{error&&<p role="alert">{error}</p>}</section></>
}
export function Mlops(){
 const retrain=useAction('mlops/retrain'),[id,setId]=useState('');
 async function start(){try{const v=await retrain.mutateAsync({}) as Row;setId(String(v.id||v.job_id));}catch{}}
 return <><section className="card"><div className="sectionHead"><h2>Entraînement asynchrone</h2><Button onClick={start} disabled={retrain.isPending}>Lancer un entraînement</Button></div>{retrain.error&&<Failure error={retrain.error}/>}<label>Identifiant du travail<input value={id} onChange={e=>setId(e.target.value)}/></label></section>{id&&<JobStatus id={id}/>}<RemoteTable title="Expériences MLflow" path="mlops/experiments" exportable/><RemoteTable title="Versions et alias" path="mlops/models" exportable/><RemoteTable title="Indicateurs de validation" path="mlops/metrics" exportable/><Operation kind="promote"/><Operation kind="rollback"/></>
}
function JobStatus({id}:{id:string}){const job=useData<Row>('mlops/jobs/'+encodeURIComponent(id));return <section className="card"><div className="sectionHead"><h2>État du travail</h2><Button variant="secondary" onClick={()=>job.refetch()}>Actualiser</Button></div>{job.error?<Failure error={job.error}/>:job.isLoading?<Loading/>:<Table rows={asRows(job.data)}/>}</section>}

