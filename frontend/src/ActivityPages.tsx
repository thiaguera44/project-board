import { useState } from 'react';
import { Check, Clock3, History, Pencil, Trash2 } from 'lucide-react';
import PagedList from './PagedList';
import { formatDuration } from './duration';
import { statuses } from './boardConfig';
import { entryDay, type Entry, type Movement, type Project, type Task } from './types';

const jiraStates:Record<string,string>={pending:'Pendente',failed:'Falhou',uncertain:'Em conferência',sent:'Enviado',unlinked:'Sem vínculo'};

/** Deleting is local only: hours that reached (or may have reached) Jira stay there, so the question says it. */
export const deleteEntryQuestion=(entry:Entry)=>{
 const question='Excluir este registro de horas?';
 if(entry.jira_state==='sent')return `${question}\n\nEle já foi enviado ao Jira. A exclusão vale só aqui: as horas continuam no Jira e, se for o caso, precisam ser removidas por lá.`;
 if(entry.jira_state==='uncertain')return `${question}\n\nO envio ao Jira ainda não foi confirmado e as horas podem já estar lá. A exclusão vale só aqui: confira no Jira se precisa removê-las também.`;
 return question;
};

export function HoursPage({entries,tasks,projects,onEdit,onDelete}:{entries:Entry[];tasks:Task[];projects:Project[];onEdit:(entry:Entry)=>void;onDelete:(entry:Entry)=>void}){
 const [project,setProject]=useState(''),[jiraFilter,setJiraFilter]=useState('');
 const tasksById=new Map(tasks.map(task=>[task.id,task]));
 const jiraState=(entry:Entry)=>{
  if(entry.jira_state&&entry.jira_state!=='pending')return entry.jira_state;
  return tasksById.get(entry.task_id)?.jira?'pending':'unlinked';
 };
 const filtered=entries.filter(entry=>(!project||String(tasksById.get(entry.task_id)?.project_id)===project)&&(!jiraFilter||jiraState(entry)===jiraFilter)).sort((a,b)=>entryDay(b).localeCompare(entryDay(a))||b.created_at.localeCompare(a.created_at)||b.id-a.id);
 return <section className="panel"><div className="section-heading"><h3>Registro de horas</h3></div><PagedList items={filtered} summary={rows=>`${formatDuration(rows.reduce((sum,entry)=>sum+entry.hours,0))} · ${rows.length} registros nos filtros selecionados`} searchText={entry=>`${entry.task_title} ${entry.note}`} date={entryDay} filters={<><label>Projeto<select value={project} onChange={event=>setProject(event.target.value)}><option value="">Todos</option>{projects.map(item=><option value={item.id} key={item.id}>{item.name}</option>)}</select></label><label>Situação no Jira<select value={jiraFilter} onChange={event=>setJiraFilter(event.target.value)}><option value="">Todas</option>{Object.entries(jiraStates).map(([value,name])=><option key={value} value={value}>{name}</option>)}</select></label></>} render={entry=><div className="activity" key={entry.id}><Clock3 size={18}/><div><strong>{entry.task_title}</strong><p>{entry.note||'Sem observação'} · {new Date(entryDay(entry)+'T12:00:00').toLocaleDateString('pt-BR')} · {jiraStates[jiraState(entry)]}</p></div><b>{formatDuration(entry.hours)}</b><div className="entry-actions"><button className="icon-button" aria-label={'Editar registro de '+entry.task_title} onClick={()=>onEdit(entry)}><Pencil size={14}/></button><button className="icon-button danger-icon" aria-label={'Excluir registro de '+entry.task_title} onClick={()=>onDelete(entry)}><Trash2 size={14}/></button></div></div>}/></section>;
}

export function HistoryPage({history}:{history:Movement[]}){
 const [status,setStatus]=useState('');
 return <section className="panel"><div className="section-heading"><h3>Histórico de movimentações</h3><History size={18}/></div><PagedList items={history.filter(item=>!status||item.new_status===status).slice().sort((a,b)=>b.created_at.localeCompare(a.created_at)||b.id-a.id)} searchText={item=>`${item.task_title} ${statuses[item.old_status]} ${statuses[item.new_status]}`} date={item=>item.created_at} filters={<label>Status de destino<select value={status} onChange={event=>setStatus(event.target.value)}><option value="">Todos</option>{Object.entries(statuses).map(([value,name])=><option value={value} key={value}>{name}</option>)}</select></label>} render={item=><div className="activity" key={item.id}><Check size={18}/><div><strong>{item.task_title}</strong><p>{statuses[item.old_status]} → {statuses[item.new_status]}</p></div><small>{new Date(item.created_at).toLocaleString('pt-BR')}</small></div>}/></section>;
}
