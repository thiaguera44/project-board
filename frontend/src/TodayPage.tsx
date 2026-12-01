import { AlertTriangle, ArrowUpRight, BellRing, ChevronRight, Clock3, Play, Send } from 'lucide-react';
import TaskTable from './TaskTable';
import { formatDuration } from './duration';
import { entryDay, type Board, type Task } from './types';

type Props={
 board:Board;
 today:string;
 alertCount:number;
 overdueCount:number;
 busy:boolean;
 projectName:(id:number)=>string;
 taskHours:(id:number)=>number;
 hasTimer:(id:number)=>boolean;
 onStart:(task:Task)=>void;
 onHours:(task:Task)=>void;
 onEdit:(task:Task)=>void;
 onAlerts:()=>void;
 onPage:(page:string)=>void;
 jiraConflicts?:number;
};

const addDays=(day:string,days:number)=>{const date=new Date(day+'T12:00:00');date.setDate(date.getDate()+days);return date.toLocaleDateString('en-CA');};

/** Home screen: what is running now, today's hours and what still has to reach Jira. */
export default function TodayPage({jiraConflicts=0,board,today,alertCount,overdueCount,busy,projectName,taskHours,hasTimer,onStart,onHours,onEdit,onAlerts,onPage}:Props){
 const linked=new Set(board.tasks.filter(task=>task.jira).map(task=>task.id));
 const todayHours=board.entries.filter(entry=>entryDay(entry)===today).reduce((sum,entry)=>sum+entry.hours,0);
 const pending=board.entries.filter(entry=>linked.has(entry.task_id)&&(!entry.jira_state||['pending','failed'].includes(entry.jira_state)));
 const pendingHours=pending.reduce((sum,entry)=>sum+entry.hours,0);
 const doing=board.tasks.filter(task=>task.status==='doing');
 const weekEnd=addDays(today,7);
 const upcoming=board.tasks.filter(task=>task.status!=='done'&&task.due_date&&task.due_date<=weekEnd).sort((a,b)=>a.due_date.localeCompare(b.due_date));
 const running=board.active_timers.filter(timer=>!timer.paused_at).length;
 const table=(tasks:Task[],key:string)=><TaskTable busy={busy} onStart={onStart} onHours={onHours} hasTimer={hasTimer} resetKey={key} tasks={tasks} projectName={projectName} taskHours={taskHours} onEdit={onEdit}/>;
 return <div className="today">
  {alertCount>0&&<button className="deadline-banner" onClick={onAlerts}><span className="deadline-banner-icon"><BellRing size={18}/></span><span><strong>{alertCount} {alertCount===1?'prazo precisa':'prazos precisam'} da sua atenção</strong><small>{overdueCount?`${overdueCount} em atraso · `:''}Clique para ver os detalhes.</small></span><ChevronRight size={17}/></button>}
  {jiraConflicts>0&&<button className="deadline-banner jira-banner" onClick={()=>onPage('Integrações')}><span className="deadline-banner-icon"><AlertTriangle size={18}/></span><span><strong>{jiraConflicts} {jiraConflicts===1?'campo mudou':'campos mudaram'} aqui e no Jira</strong><small>Escolha qual valor fica.</small></span><ChevronRight size={17}/></button>}
  <div className="today-summary">
   <section className="stat"><div className="stat-top"><span>Horas hoje</span><div className="stat-icon blue"><Clock3 size={17}/></div></div><strong>{formatDuration(todayHours)}</strong><small>{running?`${running} ${running===1?'cronômetro rodando':'cronômetros rodando'}`:'Nenhum cronômetro rodando'}</small></section>
   <section className="stat"><div className="stat-top"><span>Em andamento</span><div className="stat-icon amber"><Play size={17}/></div></div><strong>{doing.length}</strong><small>{doing.length===1?'tarefa em Fazendo':'tarefas em Fazendo'}</small></section>
   <section className={pending.length?"stat attention":"stat"}><div className="stat-top"><span>Pendente de envio ao Jira</span><div className="stat-icon purple"><Send size={17}/></div></div><strong>{formatDuration(pendingHours)}</strong><small>{pending.length} {pending.length===1?'registro':'registros'}</small>{pending.length>0&&<button type="button" className="text-button link" onClick={()=>onPage('Revisão diária')}>Revisar e enviar <ArrowUpRight size={13}/></button>}</section>
   <section className={overdueCount?"stat alert":"stat"}><div className="stat-top"><span>Prazos em 7 dias</span><div className="stat-icon red"><AlertTriangle size={17}/></div></div><strong>{upcoming.length}</strong><small>{overdueCount?`${overdueCount} em atraso`:'Nenhuma em atraso'}</small></section>
  </div>
  <section className="panel tasks-panel"><div className="section-heading"><div><h3>Em andamento</h3><p className="subtle">Tarefas na coluna Fazendo.</p></div><button className="text-button link" onClick={()=>onPage('Quadro Kanban')}>Abrir quadro <ArrowUpRight size={14}/></button></div>{doing.length?table(doing,'today-doing'):<p className="empty">Nada em andamento. Inicie um cronômetro ou mova uma tarefa para Fazendo.</p>}</section>
  {upcoming.length>0&&<section className="panel tasks-panel"><div className="section-heading"><div><h3>Prazos próximos</h3><p className="subtle">Atrasadas e que vencem nos próximos 7 dias.</p></div></div>{table(upcoming,'today-due')}</section>}
 </div>;
}
