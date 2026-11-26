export class ApiError extends Error {
  constructor(message:string, readonly status:number){super(message);}
}
export async function request<T>(path:string, method='GET', payload?:unknown):Promise<T> {
  const form=payload instanceof FormData;
  const response=await fetch('/api/gateway/'+path,{method,cache:'no-store',headers:payload&&!form?{'Content-Type':'application/json'}:undefined,body:payload?(form?payload:JSON.stringify(payload)):undefined});
  const content=await response.text();
  const value=content?JSON.parse(content):null;
  if(!response.ok) {
    const detail=value?.detail;
    throw new ApiError(typeof detail==='string'?detail:Array.isArray(detail)?detail.map(d=>d.loc?.join('.')+' · '+d.msg).join(', '):'Requête refusée',response.status);
  }
  return value as T;
}
