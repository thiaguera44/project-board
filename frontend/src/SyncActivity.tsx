import { useEffect,useState } from 'react';
import { apiRequest } from './api';
type Job={id:string;provider:string;operation:string;state:string;done:number;total:number;message:string;error:string;items:{entry_id?:number;task_id?:number;state?:string;error?:string;issue_key?:string}[];created_at:string};
const labels:Record<string,string>={import:'Importação',preview:'Prévia',hours:'Horas',status:'Status',check:'Conferência'};
const states:Record<string,string>={queued:'Na fila',running:'Em andamento',success:'Concluído',partial:'Concluído com observações',failed:'Interrompido'};
export default function SyncActivity({onOpen,onChanged,compact=false}:{compact?:boolean;onOpen:()=>void;onChanged:()=>Promise<void>}){
 const [jobs,setJobs]=useState<Job[]>([]),[error,setError]=useState('');
 useEffect(()=>{let active=true,timer:ReturnType<typeof setTimeout>|undefined;
  async function load(){clearTimeout(timer);try{const rows=await apiRequest('/sync/jobs');if(!active)return;setJobs(Array.isArray(rows)?rows.filter((job:Job)=>job.provider==='jira'):[]);setError('')}catch(e){if(active)setError((e as Error).message)}finally{if(active)timer=setTimeout(()=>void load(),3000)}}
  const finished=()=>{void load();void onChanged().catch(()=>{})};
  window.addEventListener('sync-job-created',load);window.addEventListener('sync-job-finished',finished);void load();
  return()=>{active=false;clearTimeout(timer);window.removeEventListener('sync-job-created',load);window.removeEventListener('sync-job-finished',finished)};
 },[onChanged]);
 const running=jobs.filter(j=>j.state==='queued'||j.state==='running');
 if(!jobs.length&&!error)return null;
 return <details className={compact?'sync-activity-dropdown':'panel sync-activity'}><summary>{running.length?`${running.length} operação(ões) em andamento`:compact?'Sincronizações':'Operações recentes de sincronização'}</summary><div className="sync-activity-content"><p>Você pode continuar usando o quadro durante estas operações.</p><button onClick={e=>{const panel=e.currentTarget.closest("details");if(panel)panel.open=false;onOpen()}}>Abrir central de sincronização</button>{jobs.map(job=><article className="jira-review-row" key={job.id}><strong>{job.provider==='jira'?'Jira':'Runrun.it'} · {labels[job.operation]} · {states[job.state]}</strong><p>{job.message} {job.total>0?`${job.done} de ${job.total}`:''}</p>{job.total>0&&<progress aria-label={`Andamento ${labels[job.operation]}`} value={job.done} max={job.total}/>}<small>{new Date(job.created_at).toLocaleString('pt-BR')}</small>{job.error&&<p className="error">{job.error}</p>}{job.items.length>0&&<details><summary>Resultados por tarefa ou registro ({job.items.length})</summary>{job.items.map((item,i)=><p key={i}>{item.issue_key||`#${item.entry_id||item.task_id}`} · {item.state==='sent'?'Enviado':item.state==='failed'?'Falhou':item.state||''}{item.error?` · ${item.error}`:''}</p>)}</details>}</article>)}{error&&<p role="alert">{error}</p>}</div></details>;
}
