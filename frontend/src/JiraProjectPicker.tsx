import { useEffect,useState } from 'react';
import { apiRequest } from './api';
export type JiraProject={key:string;name:string};
export default function JiraProjectPicker({value,onChange,disabled=false}:{value:string;onChange:(key:string)=>void;disabled?:boolean}){
 const [projects,setProjects]=useState<JiraProject[]>([]),[query,setQuery]=useState(''),[error,setError]=useState(''),[loading,setLoading]=useState(false);
 async function load(refresh=false){setLoading(true);setError('');try{setProjects(await apiRequest(`/integrations/jira/projects?refresh=${refresh}`))}catch(e){setError((e as Error).message)}finally{setLoading(false)}}
 useEffect(()=>{void load()},[]);
 const rows=projects.filter(p=>`${p.key} ${p.name}`.toLocaleLowerCase().includes(query.toLocaleLowerCase()));
 return <div className="jira-project-picker"><label>Buscar projeto<input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Nome ou chave do projeto" disabled={disabled}/></label><label>Projeto Jira<select value={value} onChange={e=>onChange(e.target.value)} disabled={disabled||loading}><option value="">Selecione um projeto</option>{projects.filter(p=>p.key===value||rows.includes(p)).map(p=><option key={p.key} value={p.key}>{p.key} · {p.name}</option>)}</select></label><button type="button" disabled={disabled||loading} onClick={()=>void load(true)}>Atualizar projetos</button>{error&&<p role="alert" className="error">{error}</p>}</div>;
}
