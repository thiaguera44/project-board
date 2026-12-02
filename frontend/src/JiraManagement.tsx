import JiraReconciliation from './JiraReconciliation';
import { useEffect,useState,type ReactNode } from 'react';
import { ArrowLeftRight, Clock3, Download, History, RefreshCw, Send, UserRound } from 'lucide-react';
import { JiraRow, JiraSwitch, JiraTabs, StateFilters, syncStates } from './JiraUi';
import { apiRequest } from './api';
import JiraImportPanel from './JiraImportPanel';
import PagedList from './PagedList';
import { formatDuration } from './duration';
type Preferences={fallback_assignee:string;account_name?:string;auto_sync_hours:boolean;status_on_move?:boolean;refresh_on_open?:boolean};
type Hour={id:number;task_title:string;issue_key:string;hours:number;created_at:string;note:string;state:string;error:string;sendable:boolean};
type Log={id:number;operation:string;status:string;message:string;created_at:string};
export default function JiraManagement({onChanged,account}:{onChanged:()=>Promise<void>;account?:ReactNode}){
 const [preferences,setPreferences]=useState<Preferences>({fallback_assignee:'',auto_sync_hours:false,status_on_move:true}),[hours,setHours]=useState<Hour[]>([]),[logs,setLogs]=useState<Log[]>([]),[filter,setFilter]=useState('pending'),[busy,setBusy]=useState(false),[error,setError]=useState(''),[message,setMessage]=useState(''),[tab,setTab]=useState('import');
 async function load(){const [prefs,rows,history]=await Promise.all([apiRequest('/integrations/jira/preferences'),apiRequest('/integrations/jira/hours'),apiRequest('/integrations/jira/logs')]);setPreferences({fallback_assignee:'',auto_sync_hours:false,status_on_move:true,...prefs});setHours(rows);setLogs(history)}
 useEffect(()=>{void load().catch(e=>setError((e as Error).message))},[]);
 async function action(path:string,body?:unknown){setBusy(true);setError('');setMessage('');try{const result=await apiRequest('/integrations/jira'+path,'POST',body);setMessage(`${typeof result.sent==='number'?result.sent:result.sent?1:0} envio(s) concluído(s).${result.errors?.length?' '+result.errors.join(' '):''}`);await load();await onChanged()}catch(e){setError((e as Error).message);await load().catch(()=>{})}finally{setBusy(false)}}
 // Status choices are learned on the cards and kept by the server: only these preferences are sent.
 async function save(){setBusy(true);setError('');const {fallback_assignee,auto_sync_hours,status_on_move,refresh_on_open}=preferences;try{await apiRequest('/integrations/jira/preferences','PUT',{fallback_assignee,auto_sync_hours,status_on_move:status_on_move!==false,refresh_on_open:refresh_on_open!==false});setMessage('Preferências de sincronização salvas.')}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 const counts=Object.fromEntries(Object.keys(syncStates).map(key=>[key,hours.filter(h=>h.state===key).length]));
 const attention=(counts.failed||0)+(counts.uncertain||0);
 const date=(value:string)=>value.slice(0,10).split('-').reverse().join('/');
 const tabs=[
  {id:'import',label:'Importar tarefas',icon:<Download size={15}/>},
  {id:'hours',label:'Horas',icon:<Clock3 size={15}/>,badge:attention||counts.pending,badgeTone:(attention?'danger':'info') as 'danger'|'info'},
  {id:'status',label:'Status',icon:<ArrowLeftRight size={15}/>},
  {id:'account',label:'Conta',icon:<UserRound size={15}/>},
  {id:'history',label:'Histórico',icon:<History size={15}/>},
 ];
 const panel=(id:string,children:ReactNode)=><div role="tabpanel" id={`jira-panel-${id}`} aria-labelledby={`jira-tab-${id}`} hidden={tab!==id} className="jira-tabpanel">{children}</div>;
 return <section className="panel jira-workspace" aria-label="Configurações do Jira">
  <JiraTabs idPrefix="jira" tabs={tabs} value={tab} onChange={setTab}/>
  {panel('import',<JiraImportPanel embedded onChanged={async()=>{await load();await onChanged()}}/>)}
  {panel('hours',<>
   <div className="jira-panel-head"><div><h3>Horas enviadas ao Jira</h3><p className="subtle">Envios usam a conta Atlassian conectada, na data do trabalho. Registros manuais ficam aqui para revisão.</p></div>
    <div className="jira-toolbar"><button type="button" title="Atualizar registros" aria-label="Atualizar registros" disabled={busy} onClick={()=>void load().catch(e=>setError((e as Error).message))}><RefreshCw size={15}/></button><button type="button" disabled={busy||!hours.some(h=>h.sendable&&h.state==='failed')} onClick={()=>void action('/hours/send',{retry_only:true})}>Tentar falhas novamente</button><button type="button" className="primary" disabled={busy||!hours.some(h=>h.sendable)} onClick={()=>{if(confirm('Enviar todos os registros pendentes e com falha para as respectivas tarefas Jira?'))void action('/hours/send',{})}}><Send size={15}/> Enviar pendentes</button></div></div>
   <div className="jira-setting-row"><JiraSwitch checked={preferences.auto_sync_hours} disabled={busy} onChange={value=>setPreferences({...preferences,auto_sync_hours:value})} label="Enviar automaticamente ao parar um cronômetro" hint="O novo registro vai direto para a tarefa Jira vinculada."/><button type="button" disabled={busy} onClick={()=>void save()}>Salvar preferência</button></div>
   <StateFilters counts={counts} value={filter} onChange={setFilter}/>
   <PagedList items={hours.filter(h=>!filter||h.state===filter)} empty={filter?`Nenhum registro ${syncStates[filter]?.label.toLowerCase()||''}.`:'Nenhum registro de horas vinculado ao Jira.'} searchText={h=>`${h.task_title} ${h.issue_key} ${h.note}`} date={h=>h.created_at} render={h=><JiraRow key={h.id} issueKey={h.issue_key} title={h.task_title} state={h.state} meta={<><span className="jira-mono">{formatDuration(h.hours)}</span> · {date(h.created_at)}{h.note?<> · {h.note}</>:null}</>}
    actions={h.sendable&&<button type="button" disabled={busy} onClick={()=>{if(confirm(`Enviar ${formatDuration(h.hours)} para ${h.issue_key}?`))void action(`/entries/${h.id}/send`)}}><Send size={14}/> Enviar</button>}>
    {h.error&&<p className="jira-row-error">{h.error}</p>}{h.state==='uncertain'&&<><p className="jira-row-note">Confira o registro no Jira. A repetição está bloqueada para evitar duplicação.</p><JiraReconciliation entryId={h.id} onChanged={async()=>{await load();await onChanged()}}/></>}</JiraRow>}/>
  </>)}
  {panel('status',<>
   <div className="jira-panel-head"><div><h3>Status do Jira</h3><p className="subtle">O status do Jira fica em cada tarefa e em cada projeto ligado a um épico: use “Status Jira” no cartão. As opções seguem a coluna do cartão e o workflow do Jira, e a sua escolha passa a ser usada da próxima vez que algo for para aquela coluna.</p></div>
    <div className="jira-toolbar"><button type="button" disabled={busy} onClick={()=>{if(confirm('Conferir as tarefas e os projetos vinculados e enviar ao Jira o status que estiver diferente da coluna?'))void action('/statuses/send')}}><ArrowLeftRight size={15}/> Sincronizar status agora</button></div></div>
   <div className="jira-setting-row"><JiraSwitch checked={preferences.status_on_move!==false} disabled={busy} onChange={value=>setPreferences({...preferences,status_on_move:value})} label="Enviar ao Jira ao mover o cartão ou mudar o status do projeto" hint="Se houver só um status do Jira para a coluna, ou um já escolhido antes, ele é enviado na hora. Com mais de uma opção, o cartão mostra “Escolher status Jira”."/><button type="button" disabled={busy} onClick={()=>void save()}>Salvar preferência</button></div>
   <p className="subtle">As mudanças feitas no Jira chegam ao abrir o app e a cada 15 minutos. Tarefas locais vinculadas ao mesmo item precisam ter o mesmo status. Transições com campos obrigatórios devem ser concluídas no Jira.</p>
  </>)}
  {panel('account',<>
   <div className="jira-panel-head"><div><h3>Conta e responsável</h3><p className="subtle">{preferences.account_name?`Conta Atlassian: ${preferences.account_name}. `:''}Os registros de horas usam a conta conectada.</p></div></div>
   {account}
   <div className="jira-field-row"><label>Responsável local padrão<input maxLength={120} disabled={busy} value={preferences.fallback_assignee} onChange={e=>setPreferences({...preferences,fallback_assignee:e.target.value})}/><small>Usado só nas importações que chegam sem responsável no Jira.</small></label>
    <div className="jira-toolbar"><button type="button" disabled={busy} onClick={()=>void apiRequest('/profile').then(profile=>setPreferences({...preferences,fallback_assignee:profile.display_name})).catch(e=>setError((e as Error).message))}>Usar meu perfil</button><button type="button" className="primary" disabled={busy} onClick={()=>void save()}>Salvar</button></div></div>
  </>)}
  {panel('history',<>
   <div className="jira-panel-head"><div><h3>Histórico da integração</h3><p className="subtle">Importações, envios e sincronizações feitas neste computador.</p></div></div>
   <PagedList items={logs} empty="Nenhuma operação registrada ainda." searchText={l=>`${l.operation} ${l.message}`} date={l=>l.created_at} render={l=><JiraRow key={l.id} title={l.message} state={l.status==='success'?'sent':'failed'} stateLabel={l.status==='success'?'Concluído':'Falha'} meta={new Date(l.created_at).toLocaleString('pt-BR')}/>}/>
  </>)}
  <div className="jira-live-region" aria-live="polite">{busy&&<p role="status" className="jira-feedback">Sincronização em andamento…</p>}{message&&<p role="status" className="jira-feedback">{message}</p>}</div>{error&&<p role="alert" className="error">{error}</p>}
 </section>;
}
