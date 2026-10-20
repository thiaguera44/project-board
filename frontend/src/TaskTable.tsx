import ProgressiveTasks from './ProgressiveTasks';
import { Pencil } from 'lucide-react';
import RunrunBadge from './RunrunBadge';
import JiraBadge from './JiraBadge';
import { formatDuration } from './duration';
import { formatDate as fmt, priorities, recurrences, statuses } from './boardConfig';
import type { Task } from './types';

type Props={resetKey?:string;tasks:Task[];projectName:(id:number)=>string;taskHours:(id:number)=>number;onEdit:(task:Task)=>void};
export default function TaskTable({tasks,projectName,taskHours,onEdit,resetKey=''}:Props){
 return <ProgressiveTasks items={tasks} step={8} resetKey={resetKey} label="Tarefas e prazos">{visible=><div className="table-scroll"><table><thead><tr>{['Tarefa','Projeto','Prioridade','Status','Prazo','Estimadas','Registradas',''].map((s,i)=><th key={i}>{s}</th>)}</tr></thead><tbody>{visible.map(t=><tr key={t.id}><td><div className="table-task-title"><button className="text-button task-title" onClick={()=>onEdit(t)}>{t.title}</button><RunrunBadge task={t} compact/><JiraBadge task={t} compact/></div><small>{t.assignee}{t.recurrence!=='none'?` · ${recurrences[t.recurrence]}`:''}</small></td><td>{projectName(t.project_id)}</td><td><span className={'badge '+t.priority}>{priorities[t.priority]}</span></td><td><span className={'badge '+t.status}>{statuses[t.status]}</span></td><td>{fmt(t.due_date)}</td><td>{formatDuration(t.estimated_hours)}</td><td>{formatDuration(taskHours(t.id))}</td><td><button className="icon-button" aria-label={'Editar '+t.title} onClick={()=>onEdit(t)}><Pencil size={14}/></button></td></tr>)}</tbody></table>{!tasks.length&&<div className="empty">Nenhuma tarefa encontrada. Crie uma tarefa ou ajuste os filtros.</div>}</div>}</ProgressiveTasks>;
}
