import { useEffect,useRef,useState } from 'react';
import { AlertTriangle, ChevronDown } from 'lucide-react';
import { apiRequest } from './api';
import type { JiraStatusInfo } from './types';
import './jira.css';

/** What the API returns: the Jira statuses this issue can take for one local column. */
export type JiraStatusOptions={current:JiraStatusInfo;column:string;options:JiraStatusInfo[];fallback:boolean;remembered:string};
type Kind='task'|'project';

const base=(kind:Kind,id:number)=>kind==='task'?`/integrations/jira/tasks/${id}`:`/integrations/jira/local-projects/${id}`;
export const loadJiraStatuses=(kind:Kind,id:number,column:string):Promise<JiraStatusOptions>=>apiRequest(`${base(kind,id)}/jira-statuses?column=${encodeURIComponent(column)}`);
export const chooseJiraStatus=(kind:Kind,id:number,statusId:string,column?:string)=>apiRequest(`${base(kind,id)}/jira-status`,'PUT',{status_id:statusId,column});

/** The Jira status no longer belongs to the local column: the person picks one. */
export const needsJiraChoice=(status:JiraStatusInfo|null|undefined,column:string)=>Boolean(status?.column&&status.column!==column);

type ChipProps={kind:Kind;id:number;column:string;issueKey:string;status?:JiraStatusInfo|null;disabled?:boolean;onChanged:()=>Promise<void>|void};

/** "Status Jira" on a card: shows the Jira status and, on click, the statuses allowed for the card's column. */
export function JiraStatusChip({kind,id,column,issueKey,status,disabled,onChanged}:ChipProps){
 const [open,setOpen]=useState(false),[data,setData]=useState<JiraStatusOptions|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const select=useRef<HTMLSelectElement>(null);
 const pending=needsJiraChoice(status,column);
 useEffect(()=>{if(open&&data)select.current?.focus()},[open,data]);
 async function show(){
  setOpen(true);setError('');setData(null);
  try{setData(await loadJiraStatuses(kind,id,column))}catch(e){setError((e as Error).message)}
 }
 async function pick(statusId:string){
  if(!statusId||statusId===data?.current.id&&!pending)return setOpen(false);
  setBusy(true);setError('');
  try{await chooseJiraStatus(kind,id,statusId);setOpen(false);await onChanged()}catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 const label=status?.name||'Status Jira';
 if(!open)return <button type="button" className={'jira-status-chip'+(pending?' needs-choice':'')} disabled={disabled} onClick={()=>void show()}
  aria-label={pending?`Escolher status do Jira para ${issueKey}`:`Status do Jira de ${issueKey}: ${label}. Alterar`} title={pending?'O status no Jira não corresponde a esta coluna. Clique para escolher.':`${label} · Alterar o status no Jira`}>
  {pending?<AlertTriangle size={12} aria-hidden/>:<i aria-hidden>J</i>}<span>{pending?'Escolher status Jira':label}</span><ChevronDown size={12} aria-hidden/></button>;
 return <span className="jira-status-chip-editor" onKeyDown={e=>{if(e.key==='Escape'){e.stopPropagation();setOpen(false)}}}>
  {!data&&!error&&<span className="subtle">Carregando status…</span>}
  {data&&<select ref={select} aria-label={`Status do Jira para ${issueKey}`} disabled={busy} defaultValue={pending?'':data.current.id} onChange={e=>void pick(e.target.value)} onBlur={()=>{if(!busy)setOpen(false)}}>
   {pending&&<option value="">Escolher…</option>}
   {data.options.map(option=><option key={option.id} value={option.id}>{option.name}{option.id===data.current.id?' (atual)':''}</option>)}
  </select>}
  {data&&!data.options.length&&<small className="error">Nenhum status do Jira disponível para esta coluna.</small>}
  {error&&<small className="error" role="alert">{error}</small>}
  {error&&<button type="button" className="text-button" onClick={()=>setOpen(false)}>Fechar</button>}
 </span>;
}

type SelectProps={kind:Kind;id:number;column:string;status?:JiraStatusInfo|null};

/** "Status Jira" inside the task or project form. Sends `jira_status_id` with the form; empty keeps the automatic choice. */
export function JiraStatusSelect({kind,id,column,status}:SelectProps){
 const [data,setData]=useState<JiraStatusOptions|null>(null),[error,setError]=useState('');
 useEffect(()=>{let active=true;setData(null);setError('');
  loadJiraStatuses(kind,id,column).then(value=>{if(active)setData(value)}).catch(e=>{if(active)setError((e as Error).message)});
  return()=>{active=false}},[kind,id,column]);
 const compatible=data&&data.current.column===column;
 const remembered=data?.options.find(option=>option.id===data.remembered);
 const automatic=compatible?`${data!.current.name} (atual)`:remembered?`Automático: ${remembered.name}`:data?.options.length===1&&!data.fallback?`Automático: ${data.options[0].name}`:'Escolher (há mais de uma opção)';
 return <label className="jira-status-select">Status Jira
  <select name="jira_status_id" defaultValue="" key={column+(data?'1':'0')} disabled={!data||!data.options.length}>
   <option value="">{data?automatic:error?'Indisponível':'Carregando…'}</option>
   {data?.options.filter(option=>!(compatible&&option.id===data.current.id)).map(option=><option key={option.id} value={option.id}>{option.name}</option>)}
  </select>
  <small>{error||(data?(data.options.length?`No Jira agora: ${data.current.name||status?.name||'—'}. As opções seguem o status escolhido acima e o workflow do Jira.`:'Nenhum status do Jira corresponde a este status.'):'')}</small>
 </label>;
}
