'use client';
import {useState,type FormEvent} from 'react';
import Link from 'next/link';
import {useRouter} from 'next/navigation';
import {useQueryClient} from '@tanstack/react-query';
import {Brand} from './brand';
import {Button} from './ui/button';
import {request} from '@/lib/client';
export function Auth({register=false}:{register?:boolean}) {
 const [error,setError]=useState(''),[busy,setBusy]=useState(false);
 const router=useRouter(),client=useQueryClient();
 async function submit(e:FormEvent<HTMLFormElement>){
  e.preventDefault(); const fields=Object.fromEntries(new FormData(e.currentTarget));setBusy(true);setError('');
  try { const result=await request<{authenticated:boolean}>(register?'auth/register':'auth/login','POST',fields);
   if(register&&!result.authenticated) await request('auth/login','POST',{email:fields.email,password:fields.password});
   client.clear();router.replace('/espace/synthese');
  } catch(e){setError((e as Error).message);setBusy(false);}
 }
 return <main className="auth"><Link href="/"><Brand/></Link><form onSubmit={submit} className="authCard"><div className="eyebrow">ESPACE ENTREPRISE</div><h1>{register?'Créer un espace':'Connexion'}</h1><p>{register?'Votre organisation dispose de son propre espace achats.':'Retrouvez vos indices, budgets et alertes.'}</p>
 {register&&<label>Organisation<input name="organization" autoComplete="organization" required maxLength={160}/></label>}
 <label>Adresse e-mail<input type="email" name="email" autoComplete="email" required/></label><label>Mot de passe<input type="password" name="password" minLength={register?12:1} autoComplete={register?'new-password':'current-password'} required/></label>
 {error&&<div role="alert" className="error">{error}</div>}<Button disabled={busy}>{busy?'En cours…':register?'Créer mon compte':'Se connecter'}</Button><Link href={register?'/connexion':'/inscription'}>{register?'Déjà inscrit ? Se connecter':'Créer un compte entreprise'}</Link></form></main>
}
