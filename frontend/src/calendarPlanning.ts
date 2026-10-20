import type { Task } from './types';
export function planningWarnings(task:Task,tasks:Task[]):string[]{
 if(task.status==='done'||!task.due_date)return [];
 const warnings:string[]=[];
 const assignee=task.assignee.trim().toLocaleLowerCase('pt-BR');
 if(assignee&&tasks.filter(t=>t.status!=='done'&&t.due_date===task.due_date&&t.assignee.trim().toLocaleLowerCase('pt-BR')===assignee).length>=3)warnings.push('Três ou mais entregas abertas para o mesmo responsável neste dia.');
 if(task.dependency_ids.some(id=>{const dependency=tasks.find(t=>t.id===id);return dependency&&dependency.status!=='done'&&dependency.due_date&&dependency.due_date>task.due_date}))warnings.push('Uma dependência aberta tem prazo posterior a esta tarefa.');
 return warnings;
}
