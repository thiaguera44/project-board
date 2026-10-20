import { planningWarnings } from './calendarPlanning';
import { useInterfacePreference } from './InterfacePreferences';
import PagedList from './PagedList';
import { useState } from 'react';
import { CalendarDays, ChevronLeft, ChevronRight, CircleCheck, Plus } from 'lucide-react';
import { calendarDays, dateKey, monthKey, monthTitle, shiftDays, shiftMonth, weekDays, weekTitle } from './calendar';
import { priorities, statuses } from './boardConfig';
import type { Project, Task } from './types';
import CalendarDayDialog from './CalendarDayDialog';

type Props = { allTasks:Task[];busy:boolean;onReschedule:(task:Task,date:string)=>Promise<void>; tasks: Task[]; projects: Project[]; onEdit: (task: Task) => void; onCreate: (date?: string) => void };
const weekdays = ['SEG', 'TER', 'QUA', 'QUI', 'SEX', 'SÁB', 'DOM'];

export default function CalendarPage({ tasks, allTasks, busy, onReschedule, projects, onEdit, onCreate }: Props) {
  const [dragged,setDragged]=useState<number|null>(null),[saving,setSaving]=useState(false),[feedback,setFeedback]=useState(''),[failure,setFailure]=useState('');
  async function reschedule(task:Task,date:string){if(busy||saving||date===task.due_date)return;setSaving(true);setFailure('');try{await onReschedule(task,date);setFeedback(`Prazo de ${task.title} alterado para ${date.split('-').reverse().join('/')}.`)}catch(e){setFailure((e as Error).message)}finally{setSaving(false);setDragged(null)}}
  const today = new Date().toLocaleDateString('en-CA');
  const [view, setView] = useInterfacePreference('calendarView');
  const [cursor, setCursor] = useState(dateKey(new Date()));
  const [selectedDay, setSelectedDay] = useState<string|null>(null);
  const month = monthKey(new Date(Number(cursor.slice(0,4)), Number(cursor.slice(5,7))-1, 1));
  const days = view === 'month' ? calendarDays(month) : weekDays(cursor);
  const projectName = (id: number) => projects.find(project => project.id === id)?.name || 'Projeto';
  const dated = tasks.filter(task => task.due_date);
  const withoutDate = tasks.filter(task => !task.due_date);

  return <>
    <section className="panel calendar-panel">
      <div className="calendar-toolbar">
        <div className="title-with-icon"><CalendarDays size={19}/><div><h3>Calendário de prazos</h3><p className="subtle">{dated.length} {dated.length === 1 ? 'tarefa planejada' : 'tarefas planejadas'}</p></div></div>
        <div className="calendar-controls"><div className="calendar-view-toggle" role="group" aria-label="Tipo de calendário"><button aria-pressed={view==='month'} className={view==='month'?'active':''} onClick={()=>setView('month')}>Mês</button><button aria-pressed={view==='week'} className={view==='week'?'active':''} onClick={()=>setView('week')}>Semana</button></div><div className="calendar-navigation"><button className="icon-button" aria-label={view==='month'?'Mês anterior':'Semana anterior'} onClick={() => setCursor(view==='month'?`${shiftMonth(month,-1)}-01`:shiftDays(cursor,-7))}><ChevronLeft size={18}/></button><strong>{view==='month'?monthTitle(month):weekTitle(cursor)}</strong><button className="icon-button" aria-label={view==='month'?'Próximo mês':'Próxima semana'} onClick={() => setCursor(view==='month'?`${shiftMonth(month,1)}-01`:shiftDays(cursor,7))}><ChevronRight size={18}/></button><button onClick={() => setCursor(dateKey(new Date()))}>Hoje</button></div></div>
      </div>
      <p className="subtle">Arraste uma tarefa para outro dia para mudar o prazo. Pelo teclado, abra a tarefa e edite o campo Prazo.</p><details className="calendar-planning-help"><summary>Critérios dos avisos de planejamento</summary><p>Destacamos três ou mais entregas abertas para o mesmo responsável no mesmo dia, ou uma dependência aberta com prazo posterior. São avisos para revisão; não impedem o agendamento. Consideram todas as tarefas ativas, inclusive fora dos filtros.</p></details>{failure&&<p className="error" role="alert">{failure}</p>}{feedback&&<p role="status">{feedback}</p>}<div className="calendar-weekdays">{weekdays.map(day => <span key={day}>{day}</span>)}</div>
      <div className={view==='week'?'calendar-grid week-view':'calendar-grid'}>{days.map(day => {
        const dayTasks = dated.filter(task => task.due_date === day.date);
        return <div className={`calendar-day${day.inMonth ? '' : ' outside'}${day.date === today ? ' today' : ''}`} key={day.date} onDragOver={event=>{if(dragged!==null&&!busy&&!saving)event.preventDefault()}} onDrop={event=>{event.preventDefault();const task=tasks.find(t=>t.id===dragged);if(task)void reschedule(task,day.date)}}>
          <div className="calendar-day-heading"><button type="button" className="calendar-date-button" aria-label={`Ver tarefas de ${day.date}`} onClick={()=>setSelectedDay(day.date)}>{day.day}</button>{dayTasks.some(task=>planningWarnings(task,allTasks).length>0)&&<span className="calendar-warning" title="Revise o planejamento deste dia" aria-label="Aviso de planejamento">!</span>}<button className="icon-button calendar-add" aria-label={`Criar tarefa para ${day.date}`} onClick={() => onCreate(day.date)}><Plus size={13}/></button></div>
          <div className="calendar-events">{dayTasks.slice(0, view==='week'?5:3).map(task => <button className={`calendar-event ${task.priority} ${task.status === 'done' ? 'completed' : ''}`} key={task.id} draggable={!busy&&!saving} onDragStart={event=>{setDragged(task.id);event.dataTransfer.setData('text/plain',String(task.id));event.dataTransfer.effectAllowed='move'}} onDragEnd={()=>setDragged(null)} onClick={() => onEdit(task)} title={`${task.title} · ${projectName(task.project_id)} · ${statuses[task.status]}`}><span className="calendar-event-dot"/><span>{task.title}</span>{task.status === 'done' && <CircleCheck size={12}/>}</button>)}{dayTasks.length > (view==='week'?5:3) && <button className="calendar-more" onClick={() => setSelectedDay(day.date)} aria-label={`Ver todas as ${dayTasks.length} tarefas de ${day.date}`}>+{dayTasks.length - (view==='week'?5:3)} mais</button>}</div>
        </div>;
      })}</div>
    </section>
    {withoutDate.length > 0 && <section className="panel unscheduled-panel"><div className="section-heading"><div><h3>Tarefas sem prazo</h3><p className="subtle">Defina uma data para que apareçam no calendário.</p></div><span>{withoutDate.length}</span></div><PagedList items={withoutDate} searchText={task=>`${task.title} ${projectName(task.project_id)} ${statuses[task.status]}`} render={task => <button className="unscheduled-paged-task" key={task.id} draggable={!busy&&!saving} onDragStart={event=>{setDragged(task.id);event.dataTransfer.setData('text/plain',String(task.id));event.dataTransfer.effectAllowed='move'}} onDragEnd={()=>setDragged(null)} onClick={() => onEdit(task)}><span className={`badge ${task.priority}`}>{priorities[task.priority]}</span><span><strong>{task.title}</strong><small>{projectName(task.project_id)} · {statuses[task.status]}</small></span><ChevronRight size={15}/></button>}/></section>}
    {selectedDay&&<CalendarDayDialog allTasks={allTasks} date={selectedDay} tasks={dated.filter(task=>task.due_date===selectedDay)} projects={projects} onClose={()=>setSelectedDay(null)} onEdit={onEdit} onCreate={onCreate}/>}
  </>;
}
