import { useMemo, useState, type Dispatch, type SetStateAction } from 'react';
import { FolderKanban, ArrowUpRight, Archive, ArchiveRestore, Pencil, Trash2, Plus, ListTodo, CalendarDays } from 'lucide-react';
import { formatDate, priorities, projectStatuses, projectStatusTone } from './boardConfig';
import { formatDuration } from './duration';
import type { Board, Project } from './types';
import type { EditorState } from './WorkspaceEditorModal';

type Props={board:Board;query:string;setProject:Dispatch<SetStateAction<string>>;setPage:(value:string)=>void;setModal:Dispatch<SetStateAction<EditorState|null>>;mutate:(path:string,method:string,body?:unknown)=>Promise<void>};
const statusOf=(project:Project)=>project.status||'active';

export default function ProjectsPage({board,query,setProject,setPage,setModal,mutate}:Props){
 const [statusFilter,setStatusFilter]=useState('');
 const today=new Date().toLocaleDateString('en-CA');
 // Totals per project, computed once per board load.
 const totals=useMemo(()=>{
  const spentByTask=new Map<number,number>();
  for(const entry of board.entries)spentByTask.set(entry.task_id,(spentByTask.get(entry.task_id)||0)+entry.hours);
  const result=new Map<number,{count:number;done:number;estimated:number;spent:number}>();
  for(const task of board.tasks){
   const item=result.get(task.project_id)||{count:0,done:0,estimated:0,spent:0};
   item.count++;if(task.status==='done')item.done++;item.estimated+=task.estimated_hours;item.spent+=spentByTask.get(task.id)||0;
   result.set(task.project_id,item);
  }
  return result;
 },[board.tasks,board.entries]);
 const matching=board.projects.filter(p=>p.name.toLowerCase().includes(query.toLowerCase()));
 const visible=matching.filter(p=>!statusFilter||statusOf(p)===statusFilter);
 return <>{board.projects.length>0&&<div className="project-summary" role="group" aria-label="Filtrar projetos por status">
  <button type="button" aria-pressed={!statusFilter} onClick={()=>setStatusFilter('')}>Todos ({matching.length})</button>
  {Object.entries(projectStatuses).map(([value,name])=><button type="button" key={value} aria-pressed={statusFilter===value} onClick={()=>setStatusFilter(current=>current===value?'':value)}>{name} ({matching.filter(p=>statusOf(p)===value).length})</button>)}
 </div>}<div className="project-grid">{visible.map(p=>{const total=totals.get(p.id)||{count:0,done:0,estimated:0,spent:0};const count=total.count;const late=Boolean(p.due_date)&&p.due_date!<today&&statusOf(p)!=='done';const percent=count?Math.round(total.done/count*100):0;return <section className="panel project-card" key={p.id}><FolderKanban size={24}/><h2>{p.name}</h2>
  <div className="project-meta"><span className={'badge '+projectStatusTone[statusOf(p)]}>{projectStatuses[statusOf(p)]}</span><span className={'badge '+(p.priority||'medium')}>{priorities[p.priority||'medium']}</span>{(p.start_date||p.due_date)&&<small className={late?'late':undefined}><CalendarDays size={11}/> {p.start_date?formatDate(p.start_date):'…'} → {p.due_date?formatDate(p.due_date):'sem prazo'}{late?' · atrasado':''}</small>}</div>
  <p>{p.description||'Sem descrição'}</p>
  <small>{count} tarefas · {formatDuration(total.spent)} realizadas{total.estimated?` de ${formatDuration(total.estimated)} estimadas`:''}</small>
  {count>0&&<div className="project-progress"><span>{total.done} de {count} concluídas ({percent}%)</span><div role="progressbar" aria-label={'Progresso de '+p.name} aria-valuemin={0} aria-valuemax={100} aria-valuenow={percent}><i style={{width:percent+'%'}}/></div></div>}
  <div className="project-actions"><button onClick={()=>{setProject(String(p.id));setPage('Quadro Kanban')}}>Abrir quadro <ArrowUpRight size={14}/></button><button aria-label={'Arquivar '+p.name} title="Arquivar projeto" onClick={()=>{if(confirm('Arquivar este projeto e ocultar suas tarefas das telas principais?'))void mutate('/projects/'+p.id+'/archive','POST')}}><Archive size={15}/></button><button aria-label={'Editar '+p.name} onClick={()=>setModal({kind:'project',project:p})}><Pencil size={15}/></button>{count>0&&<button aria-label={'Remover todas as tarefas de '+p.name} title="Remover todas as tarefas" onClick={()=>{if(confirm(`Mover as ${count} tarefas de “${p.name}” para a lixeira? O projeto será mantido.`))void mutate('/projects/'+p.id+'/tasks','DELETE')}}><ListTodo size={15}/></button>}<button className="danger-icon" aria-label={'Excluir projeto e tarefas '+p.name} title="Excluir projeto e tarefas" onClick={()=>{if(confirm(`Mover “${p.name}” e suas ${count} tarefas para a lixeira? Projetos vinculados ao Jira também terão o vínculo de importação removido.`))void mutate('/projects/'+p.id+'/with-tasks','DELETE')}}><Trash2 size={15}/></button></div></section>})}{board.projects.length>0&&!visible.length&&<section className="panel empty"><p>Nenhum projeto com este status.</p></section>}{!board.projects.length&&<section className="panel empty"><FolderKanban size={30}/><h3>Seu próximo projeto começa aqui</h3><p>Crie um projeto para organizar suas primeiras tarefas.</p><button className="primary" onClick={()=>setModal({kind:'project'})}><Plus size={16}/> Criar primeiro projeto</button></section>}</div></>;
}
