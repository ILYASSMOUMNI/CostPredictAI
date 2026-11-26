'use client';
import {BarChart,Bar,CartesianGrid,Tooltip,XAxis,YAxis,ResponsiveContainer} from 'recharts';
import {useData,Loading,Failure,Empty,type Row} from './data';
export function ModelChart(){
 const q=useData<Row[]>('mlops/comparison');
 if(q.isLoading)return <Loading/>;
 if(q.error)return <Failure error={q.error}/>;
 return <section className="card"><h2>Erreur absolue moyenne en validation</h2><small>Industries manufacturières · horizon 1 mois · points d’indice</small>{q.data?.length?<div className="chart" role="img" aria-label="MAE des modèles en validation"><ResponsiveContainer><BarChart data={q.data}><CartesianGrid vertical={false}/><XAxis dataKey="model"/><YAxis/><Tooltip/><Bar dataKey="mae" fill="#078667"/></BarChart></ResponsiveContainer></div>:<Empty/>}</section>
}
