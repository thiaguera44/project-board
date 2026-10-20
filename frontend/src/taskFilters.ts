import type { Board, Task } from './types';
export type TaskFilter={query:string;project:string;priority:string;status:string;labelFilter:string;assigneeFilter:string;specialFilter:string};
export type SavedFilter=TaskFilter&{id:string;name:string};
export const emptyTaskFilter:TaskFilter={query:'',project:'',priority:'',status:'',labelFilter:'',assigneeFilter:'',specialFilter:''};
export function matchesTaskFilter(task:Task,board:Board,filter:TaskFilter,profileName:string,today:string){
 const normalize=(value:string)=>value.trim().toLocaleLowerCase('pt-BR');
 if(filter.project&&task.project_id!==Number(filter.project)||filter.priority&&task.priority!==filter.priority||filter.status&&task.status!==filter.status||filter.labelFilter&&!task.label_ids.includes(Number(filter.labelFilter)))return false;
 if(filter.assigneeFilter&&normalize(task.assignee)!==normalize(filter.assigneeFilter))return false;
 if(filter.specialFilter==='mine'&&(!profileName.trim()||normalize(task.assignee)!==normalize(profileName)))return false;
 if(filter.specialFilter==='overdue'&&(!task.due_date||task.due_date>=today||task.status==='done'))return false;
 if(filter.specialFilter==='pending_runrun'&&(!task.runrunit_id||!board.entries.some(entry=>entry.task_id===task.id&&!entry.runrunit_synced_at)))return false;
 if(filter.specialFilter==='pending_jira'&&(!task.jira||!board.entries.some(entry=>entry.task_id===task.id&&(!entry.jira_state||['pending','failed'].includes(entry.jira_state)))))return false;
 return normalize([task.title,task.assignee,board.projects.find(p=>p.id===task.project_id)?.name,...task.label_ids.map(id=>board.labels.find(label=>label.id===id)?.name)].join(' ')).includes(normalize(filter.query));
}
