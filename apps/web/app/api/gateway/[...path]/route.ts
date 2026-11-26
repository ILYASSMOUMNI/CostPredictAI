import {NextRequest, NextResponse} from 'next/server';

const api = (process.env.INTERNAL_API_URL || process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1').replace(/\/$/,'');
const cookieOptions = {httpOnly:true, sameSite:'strict' as const, path:'/'};

type Context = {params: Promise<{path:string[]}>};
async function proxy(req:NextRequest, ctx:Context) {
  const {path} = await ctx.params;
  if (!path.length || path.some(p=> !/^[\w.-]+$/.test(p) || p==='..' || p==='.')) return NextResponse.json({detail:'Route invalide'},{status:400});
  const route = path.join('/');
  const secure = req.nextUrl.protocol === 'https:' || process.env.COOKIE_SECURE === 'true';
  if (!['GET','HEAD'].includes(req.method)) {
    const origin=req.headers.get('origin');
    if (origin && new URL(origin).host !== req.headers.get('host')) return NextResponse.json({detail:'Origine refusée'},{status:403});
  }
  function clear(res:NextResponse) {
    for(const key of ['cp_access','cp_refresh']) res.cookies.set(key,'',{...cookieOptions,secure,maxAge:0});
    return res;
  }
  if(route==='auth/logout' && req.method==='POST') return clear(NextResponse.json({ok:true}));
  const contentType = req.headers.get('content-type');
  const sizeLimit=8*1024*1024;
  if(Number(req.headers.get('content-length'))>sizeLimit) return NextResponse.json({detail:'Fichier trop volumineux'},{status:413});
  const chunks:Uint8Array[]=[];
  let length=0;
  if(req.body) {
    const reader=req.body.getReader();
    for (;;) {
      const {done,value}=await reader.read();
      if(done) break;
      length+=value.byteLength;
      if(length>sizeLimit) {await reader.cancel();return NextResponse.json({detail:'Fichier trop volumineux'},{status:413});}
      chunks.push(value);
    }
  }
  const body=length?Buffer.concat(chunks):undefined;
  const send=(token?:string)=>fetch(api+'/'+path.map(encodeURIComponent).join('/')+req.nextUrl.search,{
    method:req.method, headers:{...(contentType?{'Content-Type':contentType}:{}),...(token?{Authorization:'Bearer '+token}:{})},
    body:body as BodyInit|undefined,cache:'no-store',redirect:'error',signal:AbortSignal.timeout(90000)});
  function session(res:NextResponse,tokens:{access_token:string;refresh_token?:string}) {
    res.cookies.set('cp_access',tokens.access_token,{...cookieOptions,secure});
    if(tokens.refresh_token) res.cookies.set('cp_refresh',tokens.refresh_token,{...cookieOptions,secure});
    return res;
  }
  try {
    if(route==='auth/refresh') return NextResponse.json({detail:'Route réservée au serveur'},{status:403});
    let response=await send(req.cookies.get('cp_access')?.value);
    let fresh: {access_token:string;refresh_token?:string}|undefined;
    if(!route.startsWith('auth/login') && !route.startsWith('auth/register') && response.status===401 && req.cookies.has('cp_refresh')) {
      const refresh=await fetch(api+'/auth/refresh',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({refresh_token:req.cookies.get('cp_refresh')?.value}),cache:'no-store',signal:AbortSignal.timeout(10000)});
      if(refresh.ok) {fresh=await refresh.json();response=await send(fresh?.access_token);}
    }
    if(['auth/login','auth/register'].includes(route) && response.ok) {
      const payload=await response.json();
      const result=NextResponse.json({authenticated:Boolean(payload.access_token)},{status:response.status});
      return payload.access_token?session(result,payload):result;
    }
    const result=new NextResponse(response.body,{status:response.status,headers:{'Content-Type':response.headers.get('content-type')||'application/json','Cache-Control':'no-store'}});
    if(response.status===401) return clear(result);
    return fresh?session(result,fresh):result;
  } catch {return NextResponse.json({detail:'Service indisponible. Vérifiez la connexion au serveur API.'},{status:502});}
}
export {proxy as GET,proxy as POST,proxy as PATCH,proxy as DELETE};
