import JiraReconciliation from './JiraReconciliation';
import { useEffect,useState } from 'react';
import { apiRequest } from './api';
import TaskEditorSection from './TaskEditorSection';
import { ExternalLink, KeyRound, Link2, LogOut, Pencil } from 'lucide-react';
import { siteHost } from './JiraUi';
import { formatDuration } from './duration';
import JiraManagement from './JiraManagement';
import JiraImportPanel from './JiraImportPanel';
import JiraTaskSearch from './JiraTaskSearch';
import PagedList from './PagedList';
type Status={configured:boolean;site:string;email:string};
type Info={link:{site:string;issue_key:string;summary:string;origin:string;status_error:string}|null;pending:{id:number;hours:number;note:string;created_at:string}[];records:{entry_id:number;state:string;issue_key:string;worklog_id:string;error:string}[]};

export function JiraSettings({onChanged,importOnly=false}:{onChanged:()=>Promise<void>;importOnly?:boolean}){
 const [status,setStatus]=useState<Status>({configured:false,site:'https://ionsistemas.atlassian.net',email:''}),[busy,setBusy]=useState(false),[error,setError]=useState(''),[message,setMessage]=useState(''),[editing,setEditing]=useState(false),[loaded,setLoaded]=useState(false);
 useEffect(()=>{void apiRequest('/integrations/jira').then(setStatus).catch(e=>setError((e as Error).message)).finally(()=>setLoaded(true))},[]);
 if(importOnly&&status.configured)return <JiraImportPanel embedded onChanged={onChanged}/>;
 async function save(event:React.FormEvent<HTMLFormElement>){event.preventDefault();const form=event.currentTarget,data=new FormData(form);setBusy(true);setError('');try{const result=await apiRequest('/integrations/jira','PUT',Object.fromEntries(data));setStatus(result);form.reset();window.dispatchEvent(new Event('jira-connection-changed'));setMessage(`Conexão verificada: ${result.display_name||result.email}.`);return true}catch(e){setError((e as Error).message);return false}finally{setBusy(false)}}
 async function disconnect(){if(!confirm('Remover a conexão Jira salva neste computador? Os vínculos e registros serão preservados.'))return;setBusy(true);setError('');try{await apiRequest('/integrations/jira','DELETE');setStatus({...status,configured:false});window.dispatchEvent(new Event('jira-connection-changed'));setMessage('Conexão removida.')}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 const form=<form className="jira-connect-form" key={status.site+status.email} onSubmit={event=>void save(event).then(ok=>{if(ok)setEditing(false)})}>
  <label>Endereço do Jira<input name="site" type="url" required defaultValue={status.site} placeholder="https://suaempresa.atlassian.net"/></label>
  <label>E-mail da conta Atlassian<input name="email" type="email" required defaultValue={status.email} autoComplete="username"/></label>
  <label className="jira-connect-token">Token de API sem escopos<input name="token" type="password" required maxLength={2000} autoComplete="off"/><small>Tokens com escopos usam outro endereço de API e não são suportados. No Windows, o token fica protegido pelo seu usuário do sistema e não entra nos backups.</small></label>
  <div className="jira-connect-actions"><button className="primary" disabled={busy}><KeyRound size={15}/> {busy?'Testando…':'Testar e salvar conexão'}</button>{status.configured&&<button type="button" disabled={busy} onClick={()=>setEditing(false)}>Cancelar</button>}</div>
 </form>;
 const feedback=<>{message&&<p className="jira-feedback" role="status">{message}</p>}{error&&<p className="error" role="alert">{error}</p>}</>;
 if(!loaded)return <section className="panel jira-loading" aria-busy="true"><p role="status">Carregando a conexão com o Jira…</p></section>;
 if(!status.configured)return <section className="panel jira-onboarding" aria-labelledby="jira-onboarding-title">
  <div className="jira-onboarding-intro"><span className="jira-logo" aria-hidden>J</span><div><h2 id="jira-onboarding-title">Conecte o Jira Cloud</h2><p className="subtle">Importe tarefas, envie horas e mantenha os status alinhados. Leva cerca de um minuto.</p></div></div>
  <ol className="jira-steps">
   <li><strong>Crie um token de API</strong><span>Na sua conta Atlassian, em Segurança › Tokens de API. Use um token <em>sem escopos</em>.</span><a href="https://id.atlassian.com/manage-profile/security/api-tokens" target="_blank" rel="noreferrer">Abrir página de tokens <ExternalLink size={12}/></a></li>
   <li><strong>Preencha os dados abaixo</strong><span>Endereço do Jira, seu e-mail Atlassian e o token.</span></li>
   <li><strong>Teste e salve</strong><span>Verificamos a conexão antes de salvar.</span></li>
  </ol>
  {form}{feedback}
 </section>;
 return <><JiraManagement key={status.site+status.email} onChanged={onChanged} account={<div className="jira-account">
  <div className="jira-account-info"><span className="jira-account-avatar" aria-hidden>{(status.email||'?').slice(0,1).toUpperCase()}</span><div><strong>{status.email}</strong><small>{siteHost(status.site)}</small></div></div>
  {editing?form:<div className="jira-account-actions"><button type="button" disabled={busy} onClick={()=>{setMessage('');setEditing(true)}}><Pencil size={14}/> Alterar conexão</button><button type="button" className="jira-danger-button" disabled={busy} onClick={()=>void disconnect()}><LogOut size={14}/> Desconectar</button></div>}
  {feedback}
 </div>}/></>;
}

export function JiraTaskLink({taskId,onChanged}:{taskId:number;onChanged:()=>Promise<void>}){
 const [info,setInfo]=useState<Info|null>(null),[configured,setConfigured]=useState(false),[key,setKey]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState(''),[message,setMessage]=useState('');
 async function load(){const [status,next]=await Promise.all([apiRequest('/integrations/jira'),apiRequest(`/integrations/jira/tasks/${taskId}`)]);setConfigured(status.configured);setInfo(next)}
 useEffect(()=>{void load().catch(e=>setError((e as Error).message))},[taskId]);
 async function action(path:string,method:string,body?:unknown){setBusy(true);setError('');setMessage('');try{const result=await apiRequest(path,method,body);await load();await onChanged();setMessage(result.errors?.length?`${result.sent} enviados. ${result.errors.join(' ')}`:'Operação concluída.')}catch(e){setError((e as Error).message);await load().catch(()=>{})}finally{setBusy(false)}}
 return <TaskEditorSection title="Jira" description={info?.link?`${info.link.issue_key} · ${info.link.summary}`:'Vincule uma tarefa para enviar horas'} count={info?.link?'Vinculada':undefined} icon={<Link2 size={15}/>}>
 {!configured&&<p>Configure o Jira na página Integrações.</p>}
 {info?.link&&<><p><strong>{info.link.issue_key}</strong> · {info.link.summary}</p><small>{info.link.site}</small><button type="button" disabled={busy} onClick={()=>{if(confirm('Desvincular do Jira? As horas locais e os registros já enviados serão preservados.'))void action(`/integrations/jira/tasks/${taskId}/link`,'DELETE')}}>Desvincular</button></>}
 {configured&&<><label>Chave da tarefa Jira<input value={key} maxLength={80} placeholder="Ex.: ION-123" onChange={event=>setKey(event.target.value)}/></label><button type="button" disabled={busy||!key.trim()} onClick={()=>void action(`/integrations/jira/tasks/${taskId}/link`,'PUT',{issue_key:key})}>Consultar e vincular</button></>}
 {configured&&<JiraTaskSearch busy={busy} onSelect={issueKey=>void action(`/integrations/jira/tasks/${taskId}/link`,'PUT',{issue_key:issueKey})}/>}
 {info?.link&&<><p>{info.link.origin==='imported'?'Importada do Jira':'Criada localmente e vinculada ao Jira'}</p>{info.link.status_error&&<p className="error">{info.link.status_error}</p>}<button type="button" disabled={busy||!configured} onClick={()=>{if(confirm('Conferir o status no Jira e enviar o desta coluna, se estiver diferente?'))void action(`/integrations/jira/tasks/${taskId}/status`,'POST')}}>Sincronizar status desta tarefa</button><button type="button" disabled={busy||!configured||!info.pending.length} onClick={()=>{if(confirm(`Enviar todos os registros pendentes desta tarefa para ${info.link!.issue_key}?`))void action('/integrations/jira/hours/send','POST',{task_id:taskId})}}>Enviar todas as horas pendentes ({info.pending.length})</button></>}
 {info?.link&&<><p>Confira a tarefa de destino antes de enviar. As horas serão registradas pelo usuário da conexão, na data do trabalho. A estimativa restante do Jira será preservada.</p><details><summary>Registros pendentes ({info.pending.length})</summary><PagedList items={info.pending} searchText={entry=>entry.note} date={entry=>entry.created_at} render={entry=><article key={entry.id}><strong>{formatDuration(entry.hours)} · {entry.created_at.slice(0,10).split('-').reverse().join('/')}</strong><p>{entry.note||'Sem observação'}</p><button type="button" disabled={busy||!configured} onClick={()=>{if(confirm(`Enviar ${formatDuration(entry.hours)} para ${info.link!.issue_key} no Jira?`))void action(`/integrations/jira/entries/${entry.id}/send`,'POST')}}>Enviar este registro</button></article>}/></details>{!info.pending.length&&<p>Nenhuma hora pendente de envio.</p>}</>}
 <details><summary>Histórico de envios ({info?.records.length||0})</summary><PagedList items={info?.records||[]} searchText={record=>`${record.issue_key} ${record.state} ${record.error}`} render={record=><article key={record.entry_id}><strong>Registro #{record.entry_id} · {record.issue_key} · {({sent:'Enviado',failed:'Falhou',uncertain:'Conferir no Jira'} as Record<string,string>)[record.state]}</strong>{record.worklog_id&&<small>Registro no Jira: {record.worklog_id}</small>}{record.error&&<p>{record.error}</p>}{record.state==='uncertain'&&<><p>O resultado não foi confirmado. O aplicativo bloqueia a repetição deste envio para evitar horas duplicadas. Confira o registro no Jira.</p><JiraReconciliation entryId={record.entry_id} onChanged={async()=>{await load();await onChanged()}}/></>}</article>}/></details>
 {message&&<p role="status">{message}</p>}{error&&<p className="error" role="alert">{error}</p>}
 </TaskEditorSection>;
}
