import { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, RefreshCw } from 'lucide-react';
import { apiRequest } from './api';
import { formatDate, priorities, statuses } from './boardConfig';
import { formatDuration } from './duration';

export type JiraConflict={task_id:number;issue_key:string;title:string;field:string;local:string|number;remote:string|number};
export type JiraRefreshResult={checked:number;updated:number;conflicts:JiraConflict[];skipped:string[];projects_updated:number;refreshed_at:string};

const fieldNames:Record<string,string>={title:'Título',status:'Status',due_date:'Prazo',estimated_hours:'Estimativa',assignee:'Responsável',priority:'Prioridade'};
/** A field value as the person reads it on the board. */
export function fieldValue(field:string,value:string|number){
 if(field==='status')return statuses[String(value)]||String(value);
 if(field==='priority')return priorities[String(value)]||String(value);
 if(field==='due_date')return value?formatDate(String(value)):'Sem prazo';
 if(field==='estimated_hours')return formatDuration(Number(value));
 return String(value||'—');
}
const when=(value:string)=>value?new Date(value).toLocaleString('pt-BR',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'}):'ainda não';

type Props={result:JiraRefreshResult|null;linkedTasks:number;pendingEntries:number;pendingHours:number;onResult:(result:JiraRefreshResult)=>void;onChanged:()=>Promise<void>;onReview:()=>void};

/** Jira at a glance: connection, last sync, what is pending and the conflicts to decide. */
export default function JiraOverview({result,linkedTasks,pendingEntries,pendingHours,onResult,onChanged,onReview}:Props){
 const [configured,setConfigured]=useState<boolean|null>(null),[site,setSite]=useState(''),[onOpen,setOnOpen]=useState(true),[lastAt,setLastAt]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('');
 useEffect(()=>{let active=true;void (async()=>{try{const status=await apiRequest('/integrations/jira');if(!active)return;setConfigured(status.configured);setSite(status.site);if(status.configured){const prefs=await apiRequest('/integrations/jira/preferences');if(active){setOnOpen(prefs.refresh_on_open!==false);setLastAt(prefs.last_refresh_at||'')}}}catch(e){if(active){setConfigured(false);setError((e as Error).message)}}})();return()=>{active=false}},[]);
 const shownAt=result?.refreshed_at||lastAt;
 async function run(body:Record<string,unknown>={}){setBusy(true);setError('');try{const next:JiraRefreshResult=await apiRequest('/integrations/jira/refresh','POST',body);onResult(next);setLastAt(next.refreshed_at);await onChanged()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 async function useJira(conflict:JiraConflict){
  setBusy(true);setError('');
  try{await apiRequest('/integrations/jira/refresh','POST',{keys:[conflict.issue_key],fields:[conflict.field],overwrite_conflicts:true});if(result)onResult({...result,conflicts:result.conflicts.filter(item=>item!==conflict)});await onChanged()}
  catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 async function keepLocal(conflict:JiraConflict){
  setBusy(true);setError('');
  try{await apiRequest('/integrations/jira/refresh/keep','POST',{issue_key:conflict.issue_key,fields:[conflict.field]});if(result)onResult({...result,conflicts:result.conflicts.filter(item=>item!==conflict)})}
  catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 async function toggleOnOpen(value:boolean){setOnOpen(value);try{const prefs=await apiRequest('/integrations/jira/preferences');await apiRequest('/integrations/jira/preferences','PUT',{...prefs,refresh_on_open:value},{quiet:true})}catch(e){setOnOpen(!value);setError((e as Error).message)}}
 if(configured===false)return <section className="panel jira-overview"><h3>Jira</h3><p>Conecte sua conta abaixo para importar tarefas e enviar horas.</p>{error&&<p className="error" role="alert">{error}</p>}</section>;
 const conflicts=result?.conflicts||[];
 return <section className="panel jira-overview" aria-label="Resumo do Jira">
  <div className="jira-overview-head"><div><h3>Jira {configured?<span className="jira-ok"><CheckCircle2 size={14}/> conectado</span>:null}</h3><p className="subtle">{site} · última sincronização: {when(shownAt)}</p></div>
   <div className="jira-overview-actions"><button type="button" className="primary" disabled={busy||!configured} onClick={()=>void run()}><RefreshCw size={14}/> {busy?'Sincronizando…':'Sincronizar agora'}</button>
    <label className="jira-toggle"><input type="checkbox" checked={onOpen} disabled={!configured} onChange={e=>void toggleOnOpen(e.target.checked)}/> Sincronizar ao abrir o aplicativo</label></div></div>
  <div className="jira-overview-stats">
   <div><strong>{linkedTasks}</strong><small>tarefas vinculadas</small></div>
   <div><strong>{formatDuration(pendingHours)}</strong><small>{pendingEntries} {pendingEntries===1?'registro pendente':'registros pendentes'}</small>{pendingEntries>0&&<button type="button" className="text-button link" onClick={onReview}>Revisar e enviar</button>}</div>
   <div><strong>{result?result.updated:'—'}</strong><small>atualizadas na última sincronização</small></div>
   <div className={conflicts.length?'has-conflicts':''}><strong>{conflicts.length}</strong><small>{conflicts.length===1?'conflito para decidir':'conflitos para decidir'}</small></div>
  </div>
  {conflicts.length>0&&<div className="jira-conflicts"><h4><AlertTriangle size={14}/> Alterado aqui e no Jira</h4><p className="subtle">O mesmo campo mudou nos dois lados desde a última importação. Escolha qual valor fica.</p>
   {conflicts.map(conflict=><article key={conflict.issue_key+conflict.field} className="jira-conflict"><div><strong>{conflict.issue_key} · {conflict.title}</strong><small>{fieldNames[conflict.field]||conflict.field}</small></div>
    <div className="jira-conflict-values"><span><small>No Jira</small>{fieldValue(conflict.field,conflict.remote)}</span><span><small>Aqui</small>{fieldValue(conflict.field,conflict.local)}</span></div>
    <div className="jira-conflict-actions"><button type="button" disabled={busy} onClick={()=>void useJira(conflict)}>Usar o do Jira</button><button type="button" disabled={busy} onClick={()=>void keepLocal(conflict)}>Manter o daqui</button></div></article>)}</div>}
  {result&&result.skipped.length>0&&<details><summary>Observações da última sincronização ({result.skipped.length})</summary>{result.skipped.map(line=><p key={line}>{line}</p>)}</details>}
  {error&&<p className="error" role="alert">{error}</p>}
 </section>;
}
