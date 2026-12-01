import { syncOperation } from './syncOperations';
async function request(path:string,method='GET',body?:unknown){
 let response:Response;
 try{response=await fetch('/api'+path,{method,headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined})}
 catch{throw new Error('Sem conexão com o aplicativo. Verifique se ele está aberto e tente novamente.')}
 if(!response.ok){const error=await response.json().catch(()=>null);throw new Error(typeof error?.detail==='string'?error.detail:'Não foi possível salvar. Verifique os campos.')}
 return response.json();
}
/** `quiet` skips the confirmation toast (used by background work such as the sync on open). */
export async function apiRequest(path:string,method='GET',body?:unknown,options:{quiet?:boolean}={}){
 const operation=syncOperation(path,method,body);
 if(!operation){const result=await request(path,method,body);if(method!=='GET'&&!options.quiet&&path!=='/preferences'&&!path.startsWith('/sync/jobs'))window.dispatchEvent(new CustomEvent('workspace-feedback',{detail:'Operação concluída.'}));return result;}
 let job=await request('/sync/jobs','POST',operation);
 window.dispatchEvent(new Event('sync-job-created'));
 while(job.state==='queued'||job.state==='running'){
  await new Promise(resolve=>setTimeout(resolve,700));
  job=await request(`/sync/jobs/${job.id}`);
 }
 window.dispatchEvent(new Event('sync-job-finished'));
 if(job.state==='failed')throw new Error(job.error||job.message);
 if(!options.quiet)window.dispatchEvent(new CustomEvent('workspace-feedback',{detail:job.state==='partial'?'Operação concluída com observações. Confira as sincronizações.':'Sincronização concluída.'}));
 return job.result;
}

/** Sends a file as the raw request body (no base64 inflation, streamed to disk by the API). */
export async function apiUpload(path:string,file:Blob,name:string){
 let response:Response;
 try{response=await fetch('/api'+path+'?name='+encodeURIComponent(name),{method:'POST',headers:{'Content-Type':'application/octet-stream'},body:file})}
 catch{throw new Error('Sem conexão com o aplicativo. Verifique se ele está aberto e tente novamente.')}
 if(!response.ok){const error=await response.json().catch(()=>null);throw new Error(typeof error?.detail==='string'?error.detail:'Não foi possível enviar o arquivo.')}
 window.dispatchEvent(new CustomEvent('workspace-feedback',{detail:'Operação concluída.'}));
 return response.json();
}
