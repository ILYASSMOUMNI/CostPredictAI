// End-to-end checks through the same-origin gateway and live local services.
import assert from 'node:assert/strict';
import {randomBytes} from 'node:crypto';
const origin=process.env.WEB_ORIGIN || 'http://localhost:3000';
const creds={email:'check-'+randomBytes(8).toString('hex')+'@example.test',password:randomBytes(24).toString('hex'),organization:'DEMO · vérification web'};
const base=origin+'/api/gateway/';
async function json(path,{cookie='',method='GET',payload}={}){
 const res=await fetch(base+path,{method,headers:{'Content-Type':'application/json',cookie,origin},body:payload?JSON.stringify(payload):undefined});
 const data=await res.json();
 assert.ok(res.ok,JSON.stringify(data));
 return {data,res};
}
const {res}=await json('auth/register',{method:'POST',payload:creds});
assert.match(res.headers.get('set-cookie'),/HttpOnly/i);
const {res:login}=await json('auth/login',{method:'POST',payload:{email:creds.email,password:creds.password}});
const cookie=login.headers.getSetCookie().map(c=>c.split(';')[0]).join('; ');
const {data:sectors}=await json('sectors',{cookie});
assert.ok(sectors.length);
const {data:rows}=await json('indices/history?sector='+encodeURIComponent(sectors[0]),{cookie});
assert.ok(rows.length && Number.isFinite(rows[0].value));
const {data:budget}=await json('budget/simulate',{cookie,method:'POST',payload:{budget:100000,exposure:50,price_change:10,quantity_change:0,horizon:3}});
assert.equal(budget.total,315000);
assert.ok((await fetch(origin+'/espace/budget')).ok);
const {res:logout}=await json('auth/logout',{cookie,method:'POST'});
assert.match(logout.headers.get('set-cookie'),/Max-Age=0/i);
console.log('PASS · registration, login, HttpOnly session, sector history, budget simulation, dashboard route, logout');
