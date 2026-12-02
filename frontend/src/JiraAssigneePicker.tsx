import { useEffect,useState } from 'react';
import { apiRequest } from './api';

export type JiraPerson={account_id:string;name:string};
/** '' = qualquer pessoa, 'me' = eu, 'none' = sem responsável, otherwise a Jira accountId. */
export type AssigneeChoice={value:string;name:string};
export const anyone:AssigneeChoice={value:'',name:'Qualquer pessoa'};
export const me:AssigneeChoice={value:'me',name:'Eu'};

/** Responsible-person filter: quick choices plus a search among people assignable in the Jira project. */
export default function JiraAssigneePicker({project,value,onChange,disabled=false,label='Responsável'}:{project:string;value:AssigneeChoice;onChange:(choice:AssigneeChoice)=>void;disabled?:boolean;label?:string}){
 const [query,setQuery]=useState(''),[people,setPeople]=useState<JiraPerson[]>([]),[loading,setLoading]=useState(false),[error,setError]=useState('');
 useEffect(()=>{setPeople([]);setQuery('');setError('')},[project]);
 useEffect(()=>{
  const term=query.trim();if(!project||term.length<2){setPeople([]);return}
  let active=true;const timer=setTimeout(async()=>{setLoading(true);setError('');try{const rows:JiraPerson[]=await apiRequest(`/integrations/jira/projects/${project}/users?q=${encodeURIComponent(term)}`,'GET',undefined,{quiet:true});if(active)setPeople(rows)}catch(e){if(active)setError((e as Error).message)}finally{if(active)setLoading(false)}},350);
  return()=>{active=false;clearTimeout(timer)};
 },[project,query]);
 const options=[anyone,me,{value:'none',name:'Sem responsável'},...people.map(person=>({value:person.account_id,name:person.name}))];
 if(value.value&&!options.some(option=>option.value===value.value))options.push(value);
 return <div className="jira-assignee-picker">
  <label>{label}<select value={value.value} disabled={disabled||!project} onChange={e=>onChange(options.find(option=>option.value===e.target.value)||anyone)}>{options.map(option=><option key={option.value||'any'} value={option.value}>{option.name}</option>)}</select></label>
  <label>Buscar pessoa<input type="search" value={query} disabled={disabled||!project} placeholder="Digite 2 letras do nome" onChange={e=>setQuery(e.target.value)}/></label>
  {loading&&<small role="status">Buscando pessoas…</small>}
  {!loading&&query.trim().length>=2&&!error&&(people.length?<div className="jira-people" role="group" aria-label="Pessoas encontradas">{people.map(person=><button type="button" key={person.account_id} aria-pressed={value.value===person.account_id} disabled={disabled} onClick={()=>onChange({value:person.account_id,name:person.name})}>{person.name}</button>)}</div>:<small>Ninguém encontrado com esse nome neste projeto.</small>)}
  {error&&<small role="alert" className="error">{error}</small>}
 </div>;
}
