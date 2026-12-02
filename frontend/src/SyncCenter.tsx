import { useEffect,useState } from 'react';
import { apiRequest } from './api';
import PagedList from './PagedList';
import JiraReconciliation from './JiraReconciliation';
import { formatDuration } from './duration';
import { ArrowLeftRight, Clock3, ExternalLink, RefreshCw, Settings } from 'lucide-react';
import { JiraRow, StateFilters, relativeTime, syncStates } from './JiraUi';
type Row={id:string;entry_id?:number;task_id:number;task_title:string;project_name:string;remote:string;kind:string;state:string;error:string;hours:number;note:string;created_at:string;last_attempt:string;editable:boolean;connected:boolean};
type Overview={providers:{id:string;configured:boolean;last_operation:string;counts:Record<string,number>}[];rows:Row[]};
export default function SyncCenter({onTask,onSettings,onChanged}:{onTask:(id:number)=>void;onSettings:()=>void;onChanged:()=>Promise<void>}){
 const [data,setData]=useState<Overview>({providers:[],rows:[]}),[kind,setKind]=useState(''),[state,setState]=useState('pending'),[error,setError]=useState(''),[loading,setLoading]=useState(true);
 async function load(){try{setData(await apiRequest('/sync/overview'));setError('')}catch(e){setError((e as Error).message)}finally{setLoading(false)}}
 useEffect(()=>{void load()},[]);
 const provider=data.providers.find(p=>p.id==='jira')||data.providers[0];
 const counts=provider?.counts||Object.fromEntries(Object.keys(syncStates).map(key=>[key,data.rows.filter(r=>r.state===key).length]));
 const rows=data.rows.filter(row=>(!kind||row.kind===kind)&&(!state||row.state===state));
 const date=(value:string)=>value.slice(0,10).split('-').reverse().join('/');
 const unavailable=Boolean(error)&&!data.providers.length&&!data.rows.length;
 return <section className="sync-center panel jira-workspace" aria-busy={loading}>
  <div className="jira-panel-head"><div><h3>Envios e status {!unavailable&&!loading&&<span className={'jira-live'+(provider?.configured?'':' is-off')}><i aria-hidden/>{provider?.configured?'Jira conectado':'Jira não configurado'}</span>}</h3>
   <p className="subtle">{!unavailable&&!loading&&<>Última operação {relativeTime(provider?.last_operation||'')}. </>}Esta página usa o histórico local: abrir aqui não envia horas nem consulta o Jira.</p></div>
   <div className="jira-toolbar"><button type="button" aria-label="Atualizar central" title="Atualizar central" disabled={loading} onClick={()=>{setLoading(true);void load()}}><RefreshCw size={15} className={loading?'jira-spin':undefined}/></button><button type="button" onClick={onSettings}><Settings size={15}/> Configurar Jira</button></div></div>
  {!unavailable&&<StateFilters counts={counts} value={state} onChange={setState}/>}
  {unavailable?null:loading?<div className="jira-skeleton" role="status" aria-label="Carregando sincronizações"><i/><i/><i/></div>:<PagedList items={rows} empty={state?`Nada ${syncStates[state]?.label.toLowerCase()||''} por aqui.`:'Nenhum envio registrado ainda.'} searchText={r=>`${r.task_title} ${r.project_name} ${r.remote} ${r.note}`}
   filters={<label>Tipo<select value={kind} onChange={e=>setKind(e.target.value)}><option value="">Horas e status</option><option value="hours">Horas</option><option value="status">Status</option></select></label>}
   render={r=><JiraRow key={r.id} issueKey={r.remote} title={r.task_title} state={r.state}
    meta={<>{r.kind==='hours'?<><Clock3 size={12} aria-hidden/> <span className="jira-mono">{formatDuration(r.hours)}</span></>:<><ArrowLeftRight size={12} aria-hidden/> Status</>} · {r.project_name}{r.created_at?` · ${date(r.created_at)}`:''}{r.note?` · ${r.note}`:''}</>}
    actions={r.editable?<button type="button" onClick={()=>onTask(r.task_id)}><ExternalLink size={14}/> Abrir tarefa</button>:<small className="jira-row-note">Restaure a tarefa ou o projeto para editar.</small>}>
    {r.error&&<p className="jira-row-error">{r.error}</p>}
    {r.last_attempt&&<small className="jira-row-note">Última conferência ou tentativa: {new Date(r.last_attempt).toLocaleString('pt-BR')}</small>}
    {!r.connected&&<p className="jira-row-note">Conecte o Jira para enviar ou conferir.</p>}
    {r.state==='uncertain'&&r.entry_id&&r.connected&&<JiraReconciliation entryId={r.entry_id} onChanged={async()=>{await load();await onChanged()}}/>}
   </JiraRow>}/>}
  {error&&<div role="alert" className="error">{error}<button type="button" onClick={()=>{setLoading(true);void load()}}>Tentar novamente</button></div>}
 </section>;
}
