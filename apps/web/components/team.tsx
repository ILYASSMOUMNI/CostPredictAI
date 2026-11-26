'use client';
import {useState,type FormEvent} from 'react';
import {useAction,Failure} from './data';
import {Button} from './ui/button';
export function Team({settings}:{settings:boolean}){
 const action=useAction(settings?'organization':'users',settings?'PATCH':'POST');
 const [done,setDone]=useState(false);
 async function submit(event:FormEvent<HTMLFormElement>){
  event.preventDefault();setDone(false);
  const form=event.currentTarget;
  try{await action.mutateAsync(Object.fromEntries(new FormData(form)));form.reset();setDone(true);}catch{}
 }
 return <section className="card"><h2>{settings?'Nom de l’organisation':'Créer un accès membre'}</h2><form className="operation" onSubmit={submit}>{settings?<label>Nouveau nom<input name="name" required/></label>:<><label>Adresse e-mail<input name="email" type="email" required/></label><label>Mot de passe initial<input name="password" type="password" minLength={10} required autoComplete="new-password"/></label></>}<Button disabled={action.isPending}>Enregistrer</Button></form>{action.error&&<Failure error={action.error}/>} {done&&<p role="status">Modification enregistrée.</p>}</section>
}
