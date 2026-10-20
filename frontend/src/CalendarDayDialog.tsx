import { planningWarnings } from './calendarPlanning';
import { useEffect, useRef } from 'react';
import { ChevronRight, Plus, X } from 'lucide-react';
import { priorities, statuses } from './boardConfig';
import type { Project, Task } from './types';
import './calendar-dialog.css';

type Props={allTasks:Task[];date:string;tasks:Task[];projects:Project[];onClose:()=>void;onEdit:(task:Task)=>void;onCreate:(date:string)=>void};

export default function CalendarDayDialog({allTasks,date,tasks,projects,onClose,onEdit,onCreate}:Props){
 const dialog=useRef<HTMLDialogElement>(null);
 useEffect(()=>{const element=dialog.current!;element.showModal();return()=>element.close()},[]);
 const title=new Date(date+'T12:00:00').toLocaleDateString('pt-BR',{day:'numeric',month:'long',year:'numeric'});
 return <dialog ref={dialog} className="calendar-day-dialog" aria-labelledby="calendar-day-title" onCancel={onClose} onClick={event=>{if(event.target===event.currentTarget){const box=event.currentTarget.getBoundingClientRect();if(event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom)onClose()}}}>
  <div className="section-heading"><div><h2 id="calendar-day-title">{title}</h2><p className="subtle">{tasks.length} {tasks.length===1?'tarefa neste dia':'tarefas neste dia'}</p></div><button type="button" className="icon-button" aria-label="Fechar tarefas do dia" onClick={onClose} autoFocus><X size={20}/></button></div>
  <div className="calendar-day-task-list">{tasks.map(task=><button type="button" className="calendar-day-task" key={task.id} onClick={()=>{onClose();onEdit(task)}}><span><strong>{task.title}</strong><small>{projects.find(project=>project.id===task.project_id)?.name||'Projeto'}</small>{planningWarnings(task,allTasks).map(warning=><small className="calendar-warning-copy" key={warning}>{warning}</small>)}<span className="calendar-day-badges"><span className={'badge '+task.status}>{statuses[task.status]}</span><span className={'badge '+task.priority}>{priorities[task.priority]}</span></span></span><ChevronRight size={17}/></button>)}{!tasks.length&&<p className="empty">Nenhuma tarefa neste dia.</p>}</div>
  <div className="calendar-day-dialog-actions"><button type="button" onClick={onClose}>Fechar</button><button type="button" className="primary" onClick={()=>{onClose();onCreate(date)}}><Plus size={15}/> Nova tarefa neste dia</button></div>
 </dialog>;
}
