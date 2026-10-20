import { Link2 } from 'lucide-react';
import type { Task } from './types';
export default function JiraBadge({task,compact=false}:{task:Task;compact?:boolean}){
 if(!task.jira)return null;
 const imported=task.jira.origin==='imported';
 return <span className={`runrun-origin-badge jira-origin-badge${compact?' compact':''}`} title={`${imported?'Importada do':'Vinculada ao'} Jira · ${task.jira.issue_key}`}><i aria-hidden="true">J</i>{!imported&&<Link2 size={10}/>}<span>{compact?task.jira.issue_key:imported?'Jira':'Jira vinculada'}</span></span>;
}
