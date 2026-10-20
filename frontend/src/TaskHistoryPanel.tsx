import { useEffect, useState } from 'react';
import { History } from 'lucide-react';
import { apiRequest } from './api';
import TaskEditorSection from './TaskEditorSection';
import PagedList from './PagedList';
import { statuses, priorities, recurrences } from './boardConfig';
import type { Board } from './types';

type Change={field:string;old:unknown;new:unknown};
type Activity={id:number;actor:string;action:string;created_at:string;changes:Change[]};
const names:Record<string,string>={jira_link:'Vínculo com Jira',title:'Título',project_id:'Projeto',status:'Status',priority:'Prioridade',assignee:'Responsável',due_date:'Prazo',estimated_hours:'Estimativa',is_archived:'Arquivamento',recurrence:'Recorrência',recurrence_end:'Fim da recorrência',runrunit_id:'Tarefa do Runrun.it',runrunit_board_id:'Quadro do Runrun.it',runrunit_task_title:'Nome da tarefa do Runrun.it',runrunit_board_name:'Nome do quadro do Runrun.it',label_ids:'Etiquetas',dependency_ids:'Dependências'};

export default function TaskHistoryPanel({taskId,board}:{taskId:number;board:Board}){
 const [items,setItems]=useState<Activity[]>([]),[error,setError]=useState(''),[loading,setLoading]=useState(true);
 useEffect(()=>{let active=true;setLoading(true);void apiRequest(`/tasks/${taskId}/history`).then(rows=>{if(active){setItems(rows);setError('')}}).catch(e=>{if(active)setError((e as Error).message)}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[taskId,board]);
 function value(field:string,input:unknown):string{
  if(input===null||input===undefined||input==='')return 'Não informado';
  if(field==='is_archived')return input?'Arquivada':'Ativa';
  if(field==='estimated_hours')return `${input} h`;
  if(field==='status')return statuses[String(input)]||String(input);
  if(field==='priority')return priorities[String(input)]||String(input);
  if(field==='recurrence')return recurrences[String(input)]||String(input);
  if(field==='project_id')return [...board.projects,...board.archived_projects].find(p=>p.id===input)?.name||`Projeto #${input}`;
  if(Array.isArray(input))return input.map(id=>field==='label_ids'?board.labels.find(l=>l.id===id)?.name||`Etiqueta #${id}`:[...board.tasks,...board.archived_tasks].find(t=>t.id===id)?.title||`Tarefa #${id}`).join(', ')||'Nenhuma';
  if((field==='due_date'||field==='recurrence_end')&&typeof input==='string')return input.split('-').reverse().join('/');
  return String(input);
 }
 return <TaskEditorSection title="Histórico da tarefa" description="Alterações e valores anteriores" count={items.length} icon={<History size={15}/>}>
  <p className="subtle">As alterações são registradas a partir desta atualização. O nome indica o perfil local usado no momento da alteração.</p>
  {loading?<p role="status">Carregando histórico…</p>:error?<p className="error" role="alert">{error}</p>:<PagedList items={items} searchText={item=>[item.actor,...item.changes.map(c=>`${names[c.field]||c.field} ${value(c.field,c.old)} ${value(c.field,c.new)}`)].join(' ')} date={item=>item.created_at} empty="Nenhuma alteração registrada ainda." render={item=><article className="task-history-item" key={item.id}><strong>{({created:'Tarefa criada ou recuperada',updated:'Tarefa alterada',deleted:'Tarefa enviada à lixeira'} as Record<string,string>)[item.action]||item.action}</strong><small>{item.actor} · {new Date(item.created_at).toLocaleString('pt-BR')}</small>{item.changes.map((change,index)=><p key={index}><b>{names[change.field]||change.field}</b>: {value(change.field,change.old)} → {value(change.field,change.new)}</p>)}</article>}/>}
 </TaskEditorSection>;
}
