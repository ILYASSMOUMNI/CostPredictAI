'use client';
import Link from 'next/link';
import {useState} from 'react';
import {Moon,Menu,LogOut} from 'lucide-react';
import {ModelChart} from './models';
import {Team} from './team';
import {StressTest} from './stress-test';
import {Brand} from './brand';
import {sections,titleOf} from './navigation';
import {Analysis} from './analysis';
import {Mlops,Operation,Notifications} from './operations';
import {useData,RemoteTable,Failure,Loading} from './data';
import {request} from '@/lib/client';

export function Workspace({view}:{view:string}){
 const [dark,setDark]=useState(false),[menu,setMenu]=useState(false);
 const q=useData<string[]>('sectors');
 const sectors=q.data||[];
 const tables:Record<string,[string,string][]>={
 indicateurs:[['Indice des prix à la consommation · National, base 2017','indices/consumption']],rapports:[['Historique des prévisions','forecasts/history'],['Simulations enregistrées','budget/history']],
 donnees:[['Versions des jeux','datasets'],['Qualité des données','data-quality']],
 veille:[['Secteurs suivis','watchlist']],modeles:[['Mesures par expérience','mlops/metrics'],['Classement H2O','mlops/leaderboard']],
 derive:[['Rapports de surveillance','mlops/drift']],utilisateurs:[['Équipe','users']],organisation:[['Mon organisation','organization']],
 previsions:[['Prévisions enregistrées','forecasts/history']],mlops:[['Déploiements','mlops/deployments']]};
 return <main className={'workspace '+(dark?'dark':'')}><aside className={menu?'open':''}><Brand/>{sections.map(section=><nav key={section.title}><small>{section.title}</small>{section.items.map(([key,title,Icon])=><Link className={view===key?'active':''} href={'/espace/'+key} key={key}><Icon size={16}/>{title}</Link>)}</nav>)}</aside><div className="content"><header><button aria-label="Navigation" onClick={()=>setMenu(!menu)}><Menu/></button><span>Plateforme achats / {titleOf(view)}</span><button aria-label="Changer le thème" onClick={()=>setDark(!dark)}><Moon/></button><button aria-label="Déconnexion" onClick={async()=>{await request('auth/logout','POST');location.assign('/connexion')}}><LogOut/></button></header><article className="canvas"><h1>{titleOf(view)}</h1>{q.isLoading?<Loading/>:q.error?<><Failure error={q.error}/><Link href="/connexion">Connexion</Link></>:<>
 {['synthese','historique','comparaison','risques','recommandations','indicateurs'].includes(view)&&<Analysis view={view} sectors={sectors}/>}
 {view==='previsions'&&<Operation kind="forecast" sectors={sectors}/>}
 {view==='budget'&&<Operation kind="budget"/>}
 {view==='stress-test'&&<StressTest sectors={sectors}/>}
 {view==='donnees'&&<Operation kind="import"/>}
 {view==='veille'&&<Operation kind="watch" sectors={sectors}/>}
 {view==='notifications'&&<Notifications sectors={sectors}/>}
 {view==='mlops'&&<Mlops/>}
 {view==='modeles'&&<ModelChart/>}
 {['organisation','utilisateurs'].includes(view)&&<Team settings={view==='organisation'}/>}
 {tables[view]?.map(([title,path])=><RemoteTable key={path} title={title} path={path} exportable/>)}</>}</article></div></main>
}


