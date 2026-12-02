import { useInterfacePreference } from './InterfacePreferences';
import { formatDuration } from './duration';
import { useState,type CSSProperties } from 'react';
import { CalendarDays, CircleCheck, Clock3, LockKeyhole, MessageSquare, MoreHorizontal, Pause, Play, PlayCircle, Repeat2, Square } from 'lucide-react';
import { formatDate, initials, priorities, recurrences } from './boardConfig';
import TimerElapsed from './TimerElapsed';
import type { ActiveTimer, BoardLabel, ChecklistItem, Task } from './types';
import JiraBadge from './JiraBadge';
import { JiraStatusChip } from './JiraStatusField';

type Props={onLinkJira?:()=>void;onJiraChanged?:()=>Promise<void>|void;spentHours?:number;task:Task;projectName:string;labels:BoardLabel[];checklist:ChecklistItem[];commentCount:number;pending:Task[];timer?:ActiveTimer;timerSeconds?:number;busy:boolean;dragging?:boolean;onDragState?:(active:boolean)=>void;onUp?:()=>void;onDown?:()=>void;onEdit:()=>void;onHours:()=>void;onStart:()=>void;onPause:()=>void;onResume:()=>void;onStop:()=>void};

export default function KanbanTaskCard({onLinkJira,onJiraChanged,spentHours=0,task,projectName,labels,checklist,commentCount,pending,timer,busy,dragging,onDragState,onUp,onDown,onEdit,onHours,onStart,onPause,onResume,onStop}:Props){
 const [fields]=useInterfacePreference('cardFields'),[mode]=useInterfacePreference('cardMode');
 const [grabbed,setGrabbed]=useState(false);
 // Labels, checklist and comments now live in Jira; the card keeps time, deadline and owner.
 const show=(field:string)=>!['labels','checklist','comments'].includes(field)&&fields[field]!==false;
 const done=checklist.filter(item=>item.is_done).length;
 return <article data-kanban-task={task.id} className={`task-card card-${mode}${dragging||grabbed?' is-dragging':''}`} draggable={!busy} onDragStart={event=>{event.dataTransfer.effectAllowed='move';event.dataTransfer.setData('text/plain',String(task.id));setGrabbed(true);onDragState?.(true)}} onDragEnd={()=>{setGrabbed(false);onDragState?.(false)}}>
  <div className="dashboard-widget-controls">
   <button type="button" aria-label={`Subir ${task.title}`} title="Subir na coluna" disabled={busy||!onUp} onClick={onUp}>↑</button>
   <button type="button" aria-label={`Descer ${task.title}`} title="Descer na coluna" disabled={busy||!onDown} onClick={onDown}>↓</button>
  </div>
  <div className="card-project"><span>{projectName}</span><span className="card-project-actions">{show('integrations')&&<><JiraBadge task={task}/></>}<button className="icon-button" aria-label={'Editar '+task.title} onClick={onEdit}><MoreHorizontal size={17}/></button></span></div>
  <button className="text-button card-title" onClick={onEdit}>{task.title}</button>
  <span className={'badge '+task.priority}>{priorities[task.priority]}</span>
  {task.recurrence!=='none'&&<span className="recurrence-badge" title="A próxima tarefa será criada ao concluir esta"><Repeat2 size={11}/>{recurrences[task.recurrence]}</span>}
  {pending.length>0&&<span className="blocked-badge" title={pending.map(item=>item.title).join(', ')}><LockKeyhole size={11}/>Bloqueada por {pending.length}</span>}
  {show('labels')&&task.label_ids.length>0&&<div className="task-labels">{task.label_ids.map(id=>{const label=labels.find(item=>item.id===id);return label?<span key={id} style={{'--label-color':label.color} as CSSProperties}>{label.name}</span>:null})}</div>}
  {show('checklist')&&mode==='detailed'&&checklist.length>0&&<div className="checklist-progress"><span><CircleCheck size={12}/>{done}/{checklist.length}</span><div><i style={{width:`${done/checklist.length*100}%`}}/></div></div>}
  {show('comments')&&mode==='detailed'&&commentCount>0&&<span className="comment-count"><MessageSquare size={11}/>{commentCount}</span>}
  {show('estimate')&&<TimeProgress estimated={task.estimated_hours} spent={spentHours}/>}
  <div className="card-bottom">{show('due')&&<span><CalendarDays size={12}/>{formatDate(task.due_date)}</span>}{show('assignee')&&<span className="mini-avatar" title={task.assignee}>{initials(task.assignee)}</span>}</div>
  {task.jira&&onJiraChanged&&<div className="card-jira-status"><JiraStatusChip kind="task" id={task.id} column={task.status} issueKey={task.jira.issue_key} status={task.jira.jira_status} disabled={busy} onChanged={onJiraChanged}/></div>}
  {onLinkJira&&!task.jira&&<button type="button" className="text-button card-link-jira" disabled={busy} onClick={onLinkJira}>+ Vincular ao Jira</button>}<div className="card-time"><button disabled={busy} onClick={onHours}><Clock3 size={13}/> Registrar horas</button>{timer?<><button disabled={busy} onClick={timer.paused_at?onResume:onPause}>{timer.paused_at?<PlayCircle size={13}/>:<Pause size={13}/>} {timer.paused_at?'Retomar':'Pausar'}</button><button disabled={busy} onClick={onStop}><Square size={13}/> Parar <TimerElapsed timer={timer}/></button></>:<button disabled={busy} onClick={onStart} title="Iniciar cronômetro"><Play size={13}/> Iniciar</button>}</div>
 </article>;
}

/** Estimated × tracked time: green up to 80%, amber up to 100%, red when the estimate is exceeded. */
export function TimeProgress({estimated,spent}:{estimated:number;spent:number}){
 if(!spent)return <small className="card-estimate">Estimativa · {formatDuration(estimated)}</small>;
 if(!estimated)return <small className="card-estimate">Realizado · {formatDuration(spent)} (sem estimativa)</small>;
 const ratio=spent/estimated,tone=ratio>1?' over':ratio>=.8?' near':'';
 return <div className={'time-progress'+tone} title={`${Math.round(ratio*100)}% da estimativa`}>
  <span>{formatDuration(spent)} de {formatDuration(estimated)}{ratio>1?` · excedeu ${formatDuration(spent-estimated)}`:''}</span>
  <div className="time-progress-track" role="progressbar" aria-label="Tempo realizado sobre a estimativa" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.min(100,Math.round(ratio*100))}><i style={{width:`${Math.min(100,ratio*100)}%`}}/></div>
 </div>;
}
