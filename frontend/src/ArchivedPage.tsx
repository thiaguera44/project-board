import type { Dispatch, SetStateAction } from 'react';
import { FolderKanban, ArrowUpRight, Archive, ArchiveRestore, Pencil, Trash2, Plus, ListTodo } from 'lucide-react';
import { priorities } from './boardConfig';
import type { Board } from './types';
import type { EditorState } from './WorkspaceEditorModal';

type Props={board:Board;busy:boolean;projectName:(id:number)=>string;mutate:(path:string,method:string,body?:unknown)=>Promise<boolean|void>};
export default function ArchivedPage({board,busy,projectName,mutate}:Props){
 return <div className="archive-grid"><section className="panel"><div className="section-heading"><div><h3>Projetos arquivados</h3><p className="subtle">Restaure um projeto para devolver suas tarefas ao quadro.</p></div><Archive size={18}/></div>{board.archived_projects.length?board.archived_projects.map(p=><div className="archive-row" key={p.id}><FolderKanban size={18}/><div><strong>{p.name}</strong><p>{p.description||'Sem descrição'}</p></div><button disabled={busy} onClick={()=>void mutate('/projects/'+p.id+'/restore','POST')}><ArchiveRestore size={15}/> Restaurar</button></div>):<div className="empty">Nenhum projeto arquivado.</div>}</section><section className="panel"><div className="section-heading"><div><h3>Tarefas arquivadas</h3><p className="subtle">As horas e o histórico continuam preservados.</p></div><Archive size={18}/></div>{board.archived_tasks.length?board.archived_tasks.map(t=><div className="archive-row" key={t.id}><ListTodo size={18}/><div><strong>{t.title}</strong><p>{projectName(t.project_id)} · {priorities[t.priority]}</p></div><button disabled={busy} onClick={()=>void mutate('/tasks/'+t.id+'/restore','POST')}><ArchiveRestore size={15}/> Restaurar</button></div>):<div className="empty">Nenhuma tarefa arquivada.</div>}</section></div>;
}
