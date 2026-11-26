'use client';
import {useState} from 'react';
import {useQuery,useQueryClient,useMutation} from '@tanstack/react-query';
import {request,ApiError} from '@/lib/client';
import {Button} from './ui/button';
import {Download,Inbox,RotateCw} from 'lucide-react';
import {csv} from '@/lib/analytics.mjs';

export type Row=Record<string,unknown>;
export function useData<T>(path:string,enabled=true) {
 return useQuery({queryKey:['api',path],queryFn:()=>request<T>(path),enabled});
}
export function Failure({error,retry}:{error:Error;retry?:()=>void}) {
 return <div role="alert" className="error">{error instanceof ApiError && error.status===403?'Votre rôle ne permet pas cette opération.':error.message} {retry&&<button type="button" onClick={retry}><RotateCw size={14}/> Réessayer</button>}</div>;
}
export function Empty({text='Aucune donnée disponible.'}:{text?:string}) {return <div className="empty"><Inbox size={22}/>{text}</div>;}
export function Loading(){return <div role="status" aria-label="Chargement" className="skeleton"/>}
export function formatter(x:unknown):string {
 if(x==null)return '—';
 if(typeof x==='number') return new Intl.NumberFormat('fr-MA',{maximumFractionDigits:4}).format(x);
 if(typeof x==='boolean')return x?'Oui':'Non';
 if(typeof x==='object')return JSON.stringify(x);
 return String(x);
}
const labels:Record<string,string>={sector:'Secteur',month:'Mois',value:'Indice',prediction:'Prévision',lower:'Borne basse',upper:'Borne haute',model_version:'Version',target_month:'Mois cible',horizon:'Horizon',created_at:'Création',name:'Nom',status:'Statut',role:'Rôle',email:'Adresse e-mail',read:'Lu',message:'Message',dataset:'Jeu',source:'Source',version:'Version',threshold:'Seuil',total:'Total MAD',delta:'Écart MAD',baseline:'Référence MAD'};
export function download(rows:Row[],name:string){const url=URL.createObjectURL(new Blob([csv(rows)],{type:'text/csv;charset=utf-8;'}));const a=document.createElement('a');a.href=url;a.download=name+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
export function Table({rows,exportName}:{rows:Row[],exportName?:string}) {
 const [page,setPage]=useState(0);
 if(!rows.length)return <Empty/>;
 const columns=Array.from(new Set(rows.flatMap(Object.keys)));
 const active=Math.min(page,Math.ceil(rows.length/15)-1);
 return <>{exportName&&<Button variant="secondary" onClick={()=>download(rows,exportName)}><Download size={16}/> Exporter CSV</Button>}<div className="scroll"><table><thead><tr>{columns.map(c=><th key={c}>{labels[c]||c}</th>)}</tr></thead><tbody>{rows.slice(15*active,15*active+15).map((r,i)=><tr key={i}>{columns.map(c=><td key={c}>{formatter(r[c])}</td>)}</tr>)}</tbody></table></div>{rows.length>15&&<div className="pager"><button disabled={!active} onClick={()=>setPage(active-1)}>Précédent</button><span>{active+1} / {Math.ceil(rows.length/15)}</span><button disabled={(active+1)*15>=rows.length} onClick={()=>setPage(active+1)}>Suivant</button></div>}</>;
}
export function asRows(data:unknown):Row[] {
 if(data==null)return [];
 if(Array.isArray(data))return data.map(d=>typeof d==='object'&&d!==null?d:{value:d});
 if(typeof data==='object')return [data as Row];return [{value:data}];
}
export function RemoteTable({path,title,exportable=false}:{path:string;title:string;exportable?:boolean}){
 const q=useData<unknown>(path);
 return <section className="card"><h2>{title}</h2>{q.isLoading?<Loading/>:q.error?<Failure error={q.error} retry={()=>q.refetch()}/>:<Table rows={asRows(q.data)} exportName={exportable?title:undefined}/>}</section>
}
export function useAction(path:string,method='POST'){
 const client=useQueryClient();
 return useMutation({mutationFn:(body:unknown)=>request<unknown>(path,method,body),onSuccess:()=>client.invalidateQueries({queryKey:['api']})});
}
