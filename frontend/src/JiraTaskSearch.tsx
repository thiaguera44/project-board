import { useState } from 'react';
import JiraProjectPicker from './JiraProjectPicker';
import PagedList from './PagedList';
import { apiRequest } from './api';
type Issue={key:string;fields:{summary:string;status?:{name:string}}};
export default function JiraTaskSearch({busy,onSelect}:{busy:boolean;onSelect:(key:string)=>void}){
 const [project,setProject]=useState(''),[query,setQuery]=useState(''),[rows,setRows]=useState<Issue[]>([]),[loading,setLoading]=useState(false),[error,setError]=useState(''),[searched,setSearched]=useState(false);
 async function search(){setLoading(true);setError('');try{setRows(await apiRequest(`/integrations/jira/projects/${project}/issues?q=${encodeURIComponent(query)}`));setSearched(true)}catch(e){setError((e as Error).message)}finally{setLoading(false)}}
 return <details className="jira-task-search"><summary>Buscar uma tarefa no Jira</summary><JiraProjectPicker value={project} onChange={key=>{setProject(key);setRows([]);setSearched(false)}} disabled={busy||loading}/><label>Nome ou chave da tarefa<input value={query} onChange={e=>{setQuery(e.target.value);setRows([]);setSearched(false)}} placeholder="Ex.: oferta ou ION-123" disabled={busy||loading}/></label><button type="button" disabled={busy||loading||!project} onClick={()=>void search()}>{loading?'Buscando…':'Buscar tarefas'}</button>{rows.length>100&&<p>Mostrando as primeiras 100 tarefas. Refine a busca pelo nome ou pela chave.</p>}{searched&&<PagedList items={rows.slice(0,100)} searchText={r=>`${r.key} ${r.fields.summary}`} render={r=><article key={r.key} className="jira-review-row"><strong>{r.key} · {r.fields.summary}</strong><small>{r.fields.status?.name}</small><button type="button" disabled={busy||loading} onClick={()=>onSelect(r.key)}>Vincular a esta tarefa</button></article>}/>}<p className="subtle">Mais de uma tarefa local pode compartilhar o mesmo destino no Jira.</p>{error&&<p role="alert" className="error">{error}</p>}</details>;
}
