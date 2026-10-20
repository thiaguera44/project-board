import { useState } from 'react';
import { Check, Clock3, History, Pencil, Trash2 } from 'lucide-react';
import PagedList from './PagedList';
import { formatDuration } from './duration';
import { statuses } from './boardConfig';
import type { Entry, Movement, Project, Task } from './types';

export function HoursPage({entries,tasks,projects,onEdit,onDelete}:{entries:Entry[];tasks:Task[];projects:Project[];onEdit:(entry:Entry)=>void;onDelete:(entry:Entry)=>void}){
 const [project,setProject]=useState(''),[sync,setSync]=useState('');
 const filtered=entries.filter(entry=>(!project||String(tasks.find(task=>task.id===entry.task_id)?.project_id)===project)&&(!sync||(sync==='sent'?!!entry.runrunit_synced_at:sync==='failed'?!!entry.runrunit_sync_error&&!entry.runrunit_synced_at:!entry.runrunit_synced_at&&!entry.runrunit_sync_error))).slice().sort((a,b)=>b.created_at.localeCompare(a.created_at)||b.id-a.id);
 return <section className="panel"><div className="section-heading"><h3>Registro de horas</h3></div><PagedList items={filtered} summary={rows=>`${formatDuration(rows.reduce((sum,entry)=>sum+entry.hours,0))} · ${rows.length} registros nos filtros selecionados`} searchText={entry=>`${entry.task_title} ${entry.note}`} date={entry=>entry.created_at} filters={<><label>Projeto<select value={project} onChange={event=>setProject(event.target.value)}><option value="">Todos</option>{projects.map(item=><option value={item.id} key={item.id}>{item.name}</option>)}</select></label><label>Envio ao Runrun.it<select value={sync} onChange={event=>setSync(event.target.value)}><option value="">Todos</option><option value="sent">Enviados</option><option value="pending">Não enviados</option><option value="failed">Com erro</option></select></label></>} render={entry=><div className="activity" key={entry.id}><Clock3 size={18}/><div><strong>{entry.task_title}</strong><p>{entry.note||'Sem observação'} · {new Date(entry.created_at).toLocaleDateString('pt-BR')}</p></div><b>{formatDuration(entry.hours)}</b><div className="entry-actions"><button className="icon-button" aria-label={'Editar registro de '+entry.task_title} onClick={()=>onEdit(entry)}><Pencil size={14}/></button><button className="icon-button danger-icon" aria-label={'Excluir registro de '+entry.task_title} onClick={()=>onDelete(entry)}><Trash2 size={14}/></button></div></div>}/></section>;
}

export function HistoryPage({history}:{history:Movement[]}){
 const [status,setStatus]=useState('');
 return <section className="panel"><div className="section-heading"><h3>Histórico de movimentações</h3><History size={18}/></div><PagedList items={history.filter(item=>!status||item.new_status===status).slice().sort((a,b)=>b.created_at.localeCompare(a.created_at)||b.id-a.id)} searchText={item=>`${item.task_title} ${statuses[item.old_status]} ${statuses[item.new_status]}`} date={item=>item.created_at} filters={<label>Status de destino<select value={status} onChange={event=>setStatus(event.target.value)}><option value="">Todos</option>{Object.entries(statuses).map(([value,name])=><option value={value} key={value}>{name}</option>)}</select></label>} render={item=><div className="activity" key={item.id}><Check size={18}/><div><strong>{item.task_title}</strong><p>{statuses[item.old_status]} → {statuses[item.new_status]}</p></div><small>{new Date(item.created_at).toLocaleString('pt-BR')}</small></div>}/></section>;
}
