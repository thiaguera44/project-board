import type { Board, Task } from './types';
export type TaskFilter={query:string;project:string;priority:string;status:string;labelFilter:string;assigneeFilter:string;specialFilter:string};
export type SavedFilter=TaskFilter&{id:string;name:string};
export const emptyTaskFilter:TaskFilter={query:'',project:'',priority:'',status:'',labelFilter:'',assigneeFilter:'',specialFilter:''};

// Name lookups built once per loaded list (the app replaces these arrays on every load).
const nameCache=new WeakMap<object,Map<number,string>>();
function names(rows:{id:number;name:string}[]){
 let map=nameCache.get(rows);
 if(!map){map=new Map(rows.map(row=>[row.id,row.name]));nameCache.set(rows,map);}
 return map;
}

export function matchesTaskFilter(task:Task,board:Board,filter:TaskFilter,profileName:string,today:string){
 const normalize=(value:string)=>value.trim().toLocaleLowerCase('pt-BR');
 if(filter.project&&task.project_id!==Number(filter.project)||filter.priority&&task.priority!==filter.priority||filter.status&&task.status!==filter.status||filter.labelFilter&&!task.label_ids.includes(Number(filter.labelFilter)))return false;
 if(filter.assigneeFilter&&normalize(task.assignee)!==normalize(filter.assigneeFilter))return false;
 if(filter.specialFilter==='mine'&&(!profileName.trim()||normalize(task.assignee)!==normalize(profileName)))return false;
 if(filter.specialFilter==='overdue'&&(!task.due_date||task.due_date>=today||task.status==='done'))return false;
 if(filter.specialFilter==='week'){
  const limit=new Date(today+'T12:00:00');limit.setDate(limit.getDate()+7);
  if(!task.due_date||task.status==='done'||task.due_date>limit.toLocaleDateString('en-CA'))return false;
 }
 // Runrun.it was retired; saved filters that still point to it show nothing until changed.
 if(filter.specialFilter==='pending_runrun')return false;
 if(filter.specialFilter==='pending_jira'&&(!task.jira||!board.entries.some(entry=>entry.task_id===task.id&&(!entry.jira_state||['pending','failed'].includes(entry.jira_state)))))return false;
 if(!filter.query.trim())return true; // no text search: skip building the searchable text
 const projectNames=names(board.projects),labelNames=names(board.labels);
 return normalize([task.title,task.assignee,projectNames.get(task.project_id),...task.label_ids.map(id=>labelNames.get(id))].join(' ')).includes(normalize(filter.query));
}
