import { useEffect, useState } from 'react';
import { AlertTriangle, ArrowRight, Clock3, GitMerge, Link2, RefreshCw } from 'lucide-react';
import { IssueKey, JiraSwitch, relativeTime, siteHost } from './JiraUi';
import { apiRequest } from './api';
import { formatDate, priorities, projectStatuses, statuses } from './boardConfig';
import { formatDuration } from './duration';

/** A field changed both here and in Jira since the last sync. Project conflicts (epic status) carry project_id instead of task_id. */
export type JiraConflict={task_id?:number;project_id?:number;issue_key:string;title:string;field:string;local:string|number;remote:string|number};
export type JiraRefreshResult={checked:number;updated:number;conflicts:JiraConflict[];skipped:string[];projects_updated:number;refreshed_at:string};

const fieldNames:Record<string,string>={title:'Título',status:'Status',project_status:'Status do projeto',due_date:'Prazo',estimated_hours:'Estimativa',assignee:'Responsável',priority:'Prioridade'};
/** A field value as the person reads it on the board. */
export function fieldValue(field:string,value:string|number){
 if(field==='status')return statuses[String(value)]||String(value);
 if(field==='project_status')return projectStatuses[String(value)]||String(value);
 if(field==='priority')return priorities[String(value)]||String(value);
 if(field==='due_date')return value?formatDate(String(value)):'Sem prazo';
 if(field==='estimated_hours')return formatDuration(Number(value));
 return String(value||'—');
}

type Props={result:JiraRefreshResult|null;linkedTasks:number;pendingEntries:number;pendingHours:number;onResult:(result:JiraRefreshResult)=>void;onChanged:()=>Promise<void>;onReview:()=>void};

/** Jira at a glance: connection, last sync, what is pending and the conflicts to decide. */
export default function JiraOverview({result,linkedTasks,pendingEntries,pendingHours,onResult,onChanged,onReview}:Props){
 const [configured,setConfigured]=useState<boolean|null>(null),[site,setSite]=useState(''),[onOpen,setOnOpen]=useState(true),[lastAt,setLastAt]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('');
 useEffect(()=>{let active=true;const check=async()=>{try{const status=await apiRequest('/integrations/jira');if(!active)return;setConfigured(status.configured);setSite(status.site);if(status.configured){const prefs=await apiRequest('/integrations/jira/preferences');if(active){setOnOpen(prefs.refresh_on_open!==false);setLastAt(prefs.last_refresh_at||'')}}}catch(e){if(active){setConfigured(false);setError((e as Error).message)}}};void check();window.addEventListener('jira-connection-changed',check);return()=>{active=false;window.removeEventListener('jira-connection-changed',check)}},[]);
 const shownAt=result?.refreshed_at||lastAt;
 async function run(body:Record<string,unknown>={}){setBusy(true);setError('');try{const next:JiraRefreshResult=await apiRequest('/integrations/jira/refresh','POST',body);onResult(next);setLastAt(next.refreshed_at);await onChanged()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 async function useJira(conflict:JiraConflict){
  setBusy(true);setError('');
  try{if(conflict.field==='project_status')await apiRequest('/integrations/jira/refresh/project','POST',{project_id:conflict.project_id,use:'jira'});else await apiRequest('/integrations/jira/refresh','POST',{keys:[conflict.issue_key],fields:[conflict.field],overwrite_conflicts:true});if(result)onResult({...result,conflicts:result.conflicts.filter(item=>item!==conflict)});await onChanged()}
  catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 async function keepLocal(conflict:JiraConflict){
  setBusy(true);setError('');
  try{if(conflict.field==='project_status')await apiRequest('/integrations/jira/refresh/project','POST',{project_id:conflict.project_id,use:'local'});else await apiRequest('/integrations/jira/refresh/keep','POST',{issue_key:conflict.issue_key,fields:[conflict.field]});if(result)onResult({...result,conflicts:result.conflicts.filter(item=>item!==conflict)});if(conflict.field==='project_status')await onChanged()}
  catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 async function toggleOnOpen(value:boolean){setOnOpen(value);try{const {mappings:_learned,...prefs}=await apiRequest('/integrations/jira/preferences');await apiRequest('/integrations/jira/preferences','PUT',{...prefs,refresh_on_open:value},{quiet:true})}catch(e){setOnOpen(!value);setError((e as Error).message)}}
 if(configured===false)return null;
 const conflicts=result?.conflicts||[];
 const loading=configured===null;
 return <section className="panel jira-hero" aria-label="Resumo do Jira" aria-busy={loading||busy}>
  <div className="jira-hero-head">
   <div className="jira-hero-id">
    <span className="jira-logo" aria-hidden>J</span>
    <div><h2>Jira Cloud <span className="jira-live"><i aria-hidden/>Conectado</span></h2>
     <p className="subtle">{loading?'Verificando conexão…':<>{siteHost(site)} · <span title={shownAt?new Date(shownAt).toLocaleString('pt-BR'):undefined}>sincronizado {relativeTime(shownAt)}</span></>}</p></div>
   </div>
   <div className="jira-hero-actions">
    <JiraSwitch checked={onOpen} disabled={!configured} onChange={value=>void toggleOnOpen(value)} label="Sincronizar automaticamente" hint="Ao abrir o app e a cada 15 minutos: status, títulos e prazos vindos do Jira."/>
    <button type="button" className="primary" disabled={busy||!configured} onClick={()=>void run()}><RefreshCw size={15} className={busy?'jira-spin':undefined}/> {busy?'Sincronizando…':'Sincronizar agora'}</button>
   </div>
  </div>
  <div className="jira-kpis">
   <div className="jira-kpi"><span className="jira-kpi-icon" aria-hidden><Link2 size={16}/></span><div><strong>{linkedTasks}</strong><small>{linkedTasks===1?'tarefa vinculada':'tarefas vinculadas'}</small></div></div>
   <div className={'jira-kpi'+(pendingEntries?' tone-info':'')}><span className="jira-kpi-icon" aria-hidden><Clock3 size={16}/></span><div><strong>{formatDuration(pendingHours)}</strong><small>{pendingEntries?`${pendingEntries} ${pendingEntries===1?'registro a enviar':'registros a enviar'}`:'nenhuma hora a enviar'}</small></div>
    {pendingEntries>0&&<button type="button" className="jira-kpi-action" onClick={onReview}>Revisar e enviar <ArrowRight size={13}/></button>}</div>
   <div className="jira-kpi"><span className="jira-kpi-icon" aria-hidden><RefreshCw size={16}/></span><div><strong>{result?result.updated:'—'}</strong><small>{result?`atualizadas de ${result.checked} conferidas`:'atualizadas na última sincronização'}</small></div></div>
   <div className={'jira-kpi'+(conflicts.length?' tone-danger':'')}><span className="jira-kpi-icon" aria-hidden><GitMerge size={16}/></span><div><strong>{conflicts.length}</strong><small>{conflicts.length===1?'conflito para decidir':conflicts.length?'conflitos para decidir':'nenhum conflito'}</small></div></div>
  </div>
  {conflicts.length>0&&<div className="jira-conflicts"><h4><AlertTriangle size={14}/> Alterado aqui e no Jira</h4><p className="subtle">O mesmo campo mudou nos dois lados desde a última importação. Escolha qual valor fica.</p>
   {conflicts.map(conflict=><article key={conflict.issue_key+conflict.field} className="jira-conflict"><div><span className="jira-row-title"><IssueKey value={conflict.issue_key}/><strong>{conflict.title}</strong></span><small>{fieldNames[conflict.field]||conflict.field}</small></div>
    <div className="jira-conflict-values"><span><small>No Jira</small>{fieldValue(conflict.field,conflict.remote)}</span><ArrowRight size={14} aria-hidden/><span><small>Aqui</small>{fieldValue(conflict.field,conflict.local)}</span></div>
    <div className="jira-conflict-actions"><button type="button" disabled={busy} onClick={()=>void useJira(conflict)}>Usar o do Jira</button><button type="button" disabled={busy} onClick={()=>void keepLocal(conflict)}>Manter o daqui</button></div></article>)}</div>}
  {result&&result.skipped.length>0&&<details className="jira-notes"><summary>Observações da última sincronização ({result.skipped.length})</summary>{result.skipped.map(line=><p key={line}>{line}</p>)}</details>}
  {error&&<p className="error" role="alert">{error}</p>}
 </section>;
}
