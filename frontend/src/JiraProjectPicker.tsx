import { useEffect,useState } from 'react';
import { apiRequest } from './api';
export type JiraProject={key:string;name:string;lead?:{displayName?:string}|null};
const leadName=(project:JiraProject)=>project.lead?.displayName||'';
let sharedProjects:JiraProject[]|null=null;
let sharedRequest:Promise<JiraProject[]>|null=null;
export function resetJiraProjectCache(){sharedProjects=null;sharedRequest=null}
function fetchProjects(refresh=false){
 if(!refresh&&sharedProjects)return Promise.resolve(sharedProjects);
 if(!refresh&&sharedRequest)return sharedRequest;
 const request=apiRequest(`/integrations/jira/projects?refresh=${refresh}`).then((rows:JiraProject[])=>{sharedProjects=rows;return rows}).finally(()=>{if(sharedRequest===request)sharedRequest=null});
 sharedRequest=request;return request;
}
const normal=(value:string)=>value.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase().trim();
/** Jira project chooser. Filters by name/key and, separately, by the project's responsible person (Jira project lead). */
export default function JiraProjectPicker({value,onChange,disabled=false}:{value:string;onChange:(key:string)=>void;disabled?:boolean}){
 const [projects,setProjects]=useState<JiraProject[]>([]),[query,setQuery]=useState(''),[lead,setLead]=useState(''),[error,setError]=useState(''),[loading,setLoading]=useState(false);
 async function load(refresh=false){setLoading(true);setError('');try{setProjects(await fetchProjects(refresh))}catch(e){setError((e as Error).message)}finally{setLoading(false)}}
 useEffect(()=>{void load()},[]);
 const rows=projects.filter(p=>normal(`${p.key} ${p.name}`).includes(normal(query))&&normal(leadName(p)).includes(normal(lead)));
 const filtering=Boolean(query.trim()||lead.trim());
 return <div className="jira-project-picker"><label>Buscar projeto<input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Nome ou chave do projeto" disabled={disabled}/></label><label>Responsável do projeto<input value={lead} onChange={e=>setLead(e.target.value)} placeholder="Nome de quem lidera no Jira" disabled={disabled}/></label><label>Projeto Jira<select value={value} onChange={e=>onChange(e.target.value)} disabled={disabled||loading}><option value="">{filtering?`Selecione (${rows.length} de ${projects.length})`:'Selecione um projeto'}</option>{projects.filter(p=>p.key===value||rows.includes(p)).map(p=><option key={p.key} value={p.key}>{p.key} · {p.name}{leadName(p)?` — ${leadName(p)}`:''}</option>)}</select></label><button type="button" disabled={disabled||loading} onClick={()=>void load(true)}>Atualizar projetos</button>{filtering&&!rows.length&&!loading&&<p className="subtle">Nenhum projeto com esse nome ou responsável.</p>}{error&&<p role="alert" className="error">{error}</p>}</div>;
}
