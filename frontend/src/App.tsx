import FeedbackToast from './FeedbackToast';
import FilterPanel from './FilterPanel';
import { widgets } from './LayoutPreferences';
import DashboardWidget from './DashboardWidget';
import ProgressiveTasks from './ProgressiveTasks';
import DailyTimeReview from './DailyTimeReview';
import SyncActivity from './SyncActivity';
import SyncCenter from './SyncCenter';
import { JiraSettings } from './JiraIntegration';
import SavedFiltersPanel from './SavedFiltersPanel';
import { matchesTaskFilter } from './taskFilters';
import TrashPage from './TrashPage';
import ModalFrame from './ModalFrame';
import { useInterfacePreference } from './InterfacePreferences';
import useTimerClock from './useTimerClock';
import ArchivedPage from './ArchivedPage';
import ProjectsPage from './ProjectsPage';
import TaskTable from './TaskTable';
import WorkspaceEditorModal, { type EditorState } from './WorkspaceEditorModal';
import { HoursPage, HistoryPage } from './ActivityPages';
import { formatDuration, durationFromParts } from './duration';
import AppSidebar from './AppSidebar';
import AppHeader from './AppHeader';
import { apiRequest } from './api';
import { ProfileModal, SettingsModal, type UpdateInfo } from './WorkspaceModals';
import { filterReportEntries, reportComparisons, reportCsv, reportDailyHours, reportOverdueTasks } from './report';
import { getDeadlineAlerts } from './deadlines';
import ReportsPage from './ReportsPage';
import LabelsPage from './LabelsPage';
import KanbanTaskCard from './KanbanTaskCard';
import CalendarPage from './CalendarPage';
import RunrunIntegrationPage from './RunrunIntegrationPage';
import { chartColors as colors, clockTime, deadlineLabel, defaultSettings, emptyBoard as empty, formatDate as fmt, initials, priorities, recurrences, statuses } from './boardConfig';
import type { ActiveTimer, Attachment as TaskAttachment, Board, BoardLabel, ChecklistItem, Entry, Project, Settings, Task, TaskComment } from './types';
import { useEffect, useState, type FormEvent } from 'react';
import { FolderKanban, Columns3, ListTodo, Clock3, History, Plus, ArrowUpRight, ChevronRight, X, Trash2, Pencil, Check, CircleCheck, Play, PlayCircle, Pause, Square, AlertTriangle, Download, Upload, Archive, ArchiveRestore, BellRing, MessageSquare, Paperclip, ExternalLink, Tags, Repeat2 } from 'lucide-react';
type NativeApi={save_csv?:(name:string,content:string)=>Promise<boolean>;save_pdf?:(name:string,content:string)=>Promise<boolean>;show_timer?:()=>Promise<boolean>;save_backup?:(name:string,content:string)=>Promise<boolean>;load_backup?:()=>Promise<string|null>;open_attachment?:(storedName:string)=>Promise<boolean>;check_update?:()=>Promise<UpdateInfo>;install_update?:(url:string,version:string,digest:string)=>Promise<UpdateInfo>};
const nativeApi=()=>(window as Window & {pywebview?:{api?:NativeApi}}).pywebview?.api;
export default function App(){
 const [board,setBoard]=useState<Board>(empty),[page,setPage]=useInterfacePreference('page'),[query,setQuery]=useInterfacePreference('query'),[project,setProject]=useInterfacePreference('project'),[priority,setPriority]=useInterfacePreference('priority'),[status,setStatus]=useInterfacePreference('status'),[labelFilter,setLabelFilter]=useInterfacePreference('labelFilter'),[modal,setModal]=useState<EditorState|null>(null),[error,setError]=useState(''),[loading,setLoading]=useState(true),[busy,setBusy]=useState(false),[collapsed,setCollapsed]=useInterfacePreference('collapsed');
 const [assigneeFilter,setAssigneeFilter]=useInterfacePreference('assigneeFilter'),[specialFilter,setSpecialFilter]=useInterfacePreference('specialFilter');
 const [filtersOpen,setFiltersOpen]=useState(false);
 const [density]=useInterfacePreference('density'),[dashboardHidden]=useInterfacePreference('dashboardHidden'),[dashboardOrder]=useInterfacePreference('dashboardOrder');
 const currentFilter={query,project,priority,status,labelFilter,assigneeFilter,specialFilter};
 const applyFilter=(filter:typeof currentFilter)=>{setQuery(filter.query);setProject(filter.project);setPriority(filter.priority);setStatus(filter.status);setLabelFilter(filter.labelFilter);setAssigneeFilter(filter.assigneeFilter);setSpecialFilter(filter.specialFilter)};
 const [profileName,setProfileName]=useState(''),[profileOpen,setProfileOpen]=useState(false),[profileBusy,setProfileBusy]=useState(false),[profileError,setProfileError]=useState('');
 const [settings,setSettings]=useState<Settings>(defaultSettings),[settingsOpen,setSettingsOpen]=useState(false),[settingsBusy,setSettingsBusy]=useState(false),[settingsError,setSettingsError]=useState('');
 const [reportFrom,setReportFrom]=useState(''),[reportTo,setReportTo]=useState(''),[reportProject,setReportProject]=useState('');
 const [checklistDraft,setChecklistDraft]=useState('');
 const [commentDraft,setCommentDraft]=useState('');
 const [notificationsOpen,setNotificationsOpen]=useState(false);
 const [newTaskDate,setNewTaskDate]=useState('');
 const timerSeconds=useTimerClock(board.active_timers);
 const [updateInfo,setUpdateInfo]=useState<UpdateInfo>({status:'idle'});
 async function refresh(){try{const [nextBoard,profile,nextSettings]=await Promise.all([apiRequest('/board'),apiRequest('/profile'),apiRequest('/settings')]);setBoard(nextBoard);setProfileName(profile.display_name);setSettings(nextSettings);document.title=nextSettings.board_name;if(!profile.display_name)setProfileOpen(true);setError('')}catch{setError('Não foi possível conectar à API. Inicie o backend e tente novamente.')}finally{setLoading(false)}}
 useEffect(()=>{void refresh()},[]);
 useEffect(()=>{void checkForUpdate(false)},[]);
 useEffect(()=>{if(modal||profileOpen||settingsOpen)return;let active=true;const interval=window.setInterval(()=>{void apiRequest('/board').then(next=>{if(active)setBoard(next)}).catch(()=>{})},5000);return()=>{active=false;window.clearInterval(interval)}},[modal,profileOpen,settingsOpen]);
 useEffect(()=>{if(loading)return;if(project&&!board.projects.some(item=>String(item.id)===project))setProject('');if(labelFilter&&!board.labels.some(item=>String(item.id)===labelFilter))setLabelFilter('')},[loading,board.projects,board.labels,project,labelFilter]);
 useEffect(()=>{setChecklistDraft('');setCommentDraft('')},[modal?.task?.id]);
 async function saveProfile(e:FormEvent<HTMLFormElement>){
  e.preventDefault();
  const display_name=String(new FormData(e.currentTarget).get('display_name')||'').trim();
  if(!display_name){setProfileError('Informe seu nome.');return;}
  setProfileBusy(true);setProfileError('');
  try{const profile=await apiRequest('/profile','PUT',{display_name});setProfileName(profile.display_name);setProfileOpen(false)}
  catch(e){setProfileError((e as Error).message)}finally{setProfileBusy(false)}
 }
 async function saveSettings(e:FormEvent<HTMLFormElement>){
  e.preventDefault();
  const data=new FormData(e.currentTarget);
  const board_name=String(data.get('board_name')||'').trim();
  const theme=String(data.get('theme')) as Settings['theme'];
  const appearance=String(data.get('appearance')) as Settings['appearance'];
  const notifications_enabled=data.get('notifications_enabled')==='on';
  if(!board_name){setSettingsError('Informe o nome do quadro.');return;}
  setSettingsBusy(true);setSettingsError('');
  try{const saved=await apiRequest('/settings','PUT',{board_name,theme,appearance,notifications_enabled});setSettings(saved);document.title=saved.board_name;setSettingsOpen(false)}
  catch(e){setSettingsError((e as Error).message)}finally{setSettingsBusy(false)}
 }
 async function mutate(path:string,method:string,body?:unknown){setBusy(true);try{await apiRequest(path,method,body);await refresh();setModal(null)}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 const today=new Date().toLocaleDateString('en-CA');
 const tasks=board.tasks.filter(t=>matchesTaskFilter(t,board,currentFilter,profileName,today));
 const taskHours=(id:number)=>board.entries.filter(e=>e.task_id===id).reduce((s,e)=>s+e.hours,0);
 const totalHours=tasks.reduce((s,t)=>s+taskHours(t.id),0);
 const deadlineAlerts=getDeadlineAlerts(board.tasks,today);
 const overdue=tasks.filter(t=>t.due_date&&t.due_date<today&&t.status!=='done').length;
 const done=tasks.filter(t=>t.status==='done').length;
 const projectName=(id:number)=>board.projects.find(p=>p.id===id)?.name||'Projeto';
 const timerForTask=(taskId:number)=>board.active_timers.find(timer=>timer.task_id===taskId);
 const checklistForTask=(taskId:number)=>board.checklist_items.filter(item=>item.task_id===taskId);
 const commentsForTask=(taskId:number)=>board.comments.filter(item=>item.task_id===taskId);
 const attachmentsForTask=(taskId:number)=>board.attachments.filter(item=>item.task_id===taskId);
 const pendingDependencies=(task:Task)=>task.dependency_ids.map(id=>board.tasks.find(item=>item.id===id)).filter(item=>item&&item.status!=='done') as Task[];
 function newTask(s='todo',dueDate=''){if(!board.projects.length){setModal({kind:'project'});return}setNewTaskDate(dueDate);setModal({kind:'task',status:s})}
 function move(t:Task,s:string){if(t.status!==s)void mutate('/tasks/'+t.id,'PUT',{...t,status:s,due_date:t.due_date||null})}
 function startTimer(t:Task){void mutate('/timer/start','POST',{task_id:t.id})}
 function pauseTimer(taskId:number){void mutate('/timer/'+taskId+'/pause','POST')}
 function resumeTimer(taskId:number){void mutate('/timer/'+taskId+'/resume','POST')}
 function stopTimer(taskId:number){void mutate('/timer/'+taskId+'/stop','POST')}
 function discardTimer(taskId:number){if(confirm('Descartar o tempo deste cronômetro sem registrar horas?'))void mutate('/timer/'+taskId,'DELETE')}
 const reportEntries=filterReportEntries(board.entries,board.tasks,reportFrom,reportTo,reportProject);
 async function exportReport(){
  const content=reportCsv(reportEntries,board.tasks,board.projects);
  const filename=`relatorio-${new Date().toLocaleDateString('en-CA')}.csv`;
  const native=nativeApi();
  if(native?.save_csv){try{await native.save_csv(filename,content)}catch{setError('Não foi possível salvar o relatório.')}return;}
  const link=document.createElement('a');link.href=URL.createObjectURL(new Blob(['\ufeff'+content],{type:'text/csv;charset=utf-8'}));link.download=filename;link.click();URL.revokeObjectURL(link.href);
 }
 async function openFloatingTimer(){
  const native=nativeApi();
  if(native?.show_timer){try{await native.show_timer()}catch{setError('Não foi possível abrir a janela flutuante.')}return;}
  window.open('/timer','project-board-timers','width=390,height=340');
 }
 async function checkForUpdate(manual=true){
  const native=nativeApi();if(!native?.check_update){if(manual)setUpdateInfo({status:'error',message:'A verificação está disponível no aplicativo para Windows.'});return}
  setUpdateInfo(previous=>({status:'checking',current_version:previous.current_version}));
  try{setUpdateInfo(await native.check_update())}catch{setUpdateInfo({status:'error',message:'Não foi possível consultar novas versões agora.'})}
 }
 async function installUpdate(){
  const native=nativeApi();if(!native?.install_update||!updateInfo.asset_url||!updateInfo.latest_version)return;
  setUpdateInfo(previous=>({...previous,status:'installing'}));
  try{const result=await native.install_update(updateInfo.asset_url,updateInfo.latest_version,updateInfo.asset_digest||'');if(result.status==='error')setUpdateInfo(previous=>({...previous,...result}))}
  catch{setUpdateInfo(previous=>({...previous,status:'error',message:'Não foi possível baixar a atualização.'}))}
 }
 async function exportPdfReport(){
  const comparisons=reportComparisons(board.entries,board.tasks,board.projects,reportFrom,reportTo,reportProject);
  const overdueTasks=reportOverdueTasks(board.tasks,board.projects,today,reportFrom,reportTo,reportProject);
  const daily=reportDailyHours(reportEntries);
  const total=reportEntries.reduce((sum,entry)=>sum+entry.hours,0),estimated=comparisons.reduce((sum,item)=>sum+item.estimated,0);
  const signed=(value:number)=>`${value>0?'+':value<0?'-':''}${formatDuration(Math.abs(value))}`;
  const payload={title:`${settings.board_name} · Relatório`,generated_at:new Date().toLocaleString('pt-BR'),filters:{period:`${reportFrom||'Início'} até ${reportTo||'Hoje'}`,project:board.projects.find(item=>String(item.id)===reportProject)?.name||'Todos os projetos'},summary:[['Tempo realizado',formatDuration(total)],['Tempo estimado',formatDuration(estimated)],['Diferença',signed(total-estimated)],['Tarefas atrasadas',String(overdueTasks.length)]],comparisons:comparisons.map(item=>[item.title,item.project,formatDuration(item.estimated),formatDuration(item.actual),signed(item.difference)]),overdue:overdueTasks.map(item=>[item.title,item.project,new Date(item.due_date+'T12:00:00').toLocaleDateString('pt-BR'),String(item.days)]),productivity:daily.map(item=>[new Date(item.day+'T12:00:00').toLocaleDateString('pt-BR'),formatDuration(item.hours)]),entries:reportEntries.map(entry=>[new Date(entry.created_at).toLocaleDateString('pt-BR'),board.projects.find(item=>item.id===board.tasks.find(task=>task.id===entry.task_id)?.project_id)?.name||'Removido',entry.task_title,entry.note||'',formatDuration(entry.hours)])};
  const native=nativeApi();if(native?.save_pdf){try{await native.save_pdf(`relatorio-${new Date().toLocaleDateString('en-CA')}.pdf`,JSON.stringify(payload))}catch{setError('Não foi possível salvar o relatório em PDF.')}return}window.print();
 }
 async function exportBackup(){
  setSettingsBusy(true);setSettingsError('');
  try{
   const backup=await apiRequest('/backup');
   const content=JSON.stringify(backup,null,2);
   const filename=`project-board-backup-${new Date().toLocaleDateString('en-CA')}.json`;
   const native=nativeApi();
   if(native?.save_backup){await native.save_backup(filename,content);return;}
   const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([content],{type:'application/json'}));link.download=filename;link.click();URL.revokeObjectURL(link.href);
  }catch(e){setSettingsError((e as Error).message||'Não foi possível criar o backup.')}finally{setSettingsBusy(false)}
 }
 async function applyBackup(content:string){
  let backup:unknown;
  try{backup=JSON.parse(content)}catch{throw new Error('O arquivo selecionado não contém um backup JSON válido.')}
  if(!confirm('Restaurar este backup? Os dados atuais serão substituídos pelos dados do arquivo.'))return;
  await apiRequest('/backup/restore','POST',backup);await refresh();setSettingsOpen(false);
 }
 async function importBackup(){
  setSettingsBusy(true);setSettingsError('');
  try{
   const native=nativeApi();
   if(native?.load_backup){const content=await native.load_backup();if(content)await applyBackup(content);return;}
   const input=document.createElement('input');input.type='file';input.accept='.json,application/json';
   const content=await new Promise<string|null>(resolve=>{let settled=false;const finish=(value:string|null)=>{if(settled)return;settled=true;resolve(value)};input.onchange=()=>{const file=input.files?.[0];if(!file){finish(null);return}file.text().then(finish).catch(()=>finish(null))};window.addEventListener('focus',()=>window.setTimeout(()=>finish(null),300),{once:true});input.click()});
   if(content)await applyBackup(content);
  }catch(e){setSettingsError((e as Error).message||'Não foi possível restaurar o backup.')}finally{setSettingsBusy(false)}
 }
 async function addChecklistItem(taskId:number){
  const title=checklistDraft.trim();if(!title)return;
  setBusy(true);setError('');try{await apiRequest('/tasks/'+taskId+'/checklist','POST',{title});setChecklistDraft('');await refresh()}catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 async function updateChecklistItem(item:ChecklistItem,is_done=item.is_done){
  setBusy(true);setError('');try{await apiRequest('/checklist/'+item.id,'PUT',{title:item.title,is_done});await refresh()}catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 async function removeChecklistItem(itemId:number){
  setBusy(true);setError('');try{await apiRequest('/checklist/'+itemId,'DELETE');await refresh()}catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 async function addComment(taskId:number){
  const content=commentDraft.trim();if(!content)return;
  setBusy(true);setError('');try{await apiRequest('/tasks/'+taskId+'/comments','POST',{author:profileName||'Usuário',content});setCommentDraft('');await refresh()}catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 async function removeComment(comment:TaskComment){
  if(!confirm('Excluir esta anotação?'))return;
  setBusy(true);setError('');try{await apiRequest('/comments/'+comment.id,'DELETE');await refresh()}catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 async function addAttachment(taskId:number,file:File){
  if(file.size>20*1024*1024){setError('O anexo ultrapassa o limite de 20 MB.');return}
  setBusy(true);setError('');
  try{const dataUrl=await new Promise<string>((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(String(reader.result));reader.onerror=()=>reject(new Error('Não foi possível ler o arquivo.'));reader.readAsDataURL(file)});await apiRequest('/tasks/'+taskId+'/attachments','POST',{original_name:file.name,content_base64:dataUrl.split(',')[1]||''});await refresh()}
  catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 async function openAttachment(attachment:TaskAttachment){
  const native=nativeApi();if(native?.open_attachment){if(!await native.open_attachment(attachment.stored_name))setError('Não foi possível abrir o anexo.');return}
  window.open('/api/attachments/'+attachment.id,'_blank');
 }
 async function removeAttachment(attachment:TaskAttachment){
  if(!confirm('Remover este anexo?'))return;setBusy(true);setError('');try{await apiRequest('/attachments/'+attachment.id,'DELETE');await refresh()}catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 async function submit(e:FormEvent<HTMLFormElement>){
  e.preventDefault();
  const d=Object.fromEntries(new FormData(e.currentTarget));
  if(modal?.kind==='project'){
   await mutate('/projects'+(modal.project?'/'+modal.project.id:''),modal.project?'PUT':'POST',d);
   return;
  }
  if(modal?.kind==='label'){
   await mutate('/labels'+(modal.label?'/'+modal.label.id:''),modal.label?'PUT':'POST',{name:d.name,color:d.color});
   return;
  }
  const {duration_hours,duration_minutes,...fields}=d;
  let duration:number;
  try{duration=durationFromParts(Number(duration_hours),Number(duration_minutes),modal?.kind==='hours'?24:100000,modal?.kind==='hours');}
  catch(e){setError((e as Error).message);return;}
  if(modal?.kind==='hours')await mutate('/entries'+(modal.entry?'/'+modal.entry.id:''),modal.entry?'PUT':'POST',{...fields,task_id:Number(d.task_id),hours:duration});
  else {const form=new FormData(e.currentTarget);await mutate('/tasks'+(modal?.task?'/'+modal.task.id:''),modal?.task?'PUT':'POST',{...fields,project_id:Number(d.project_id),estimated_hours:duration,due_date:d.due_date||null,recurrence_end:d.recurrence_end||null,label_ids:form.getAll('label_ids').map(Number),dependency_ids:form.getAll('dependency_ids').map(Number)});}
 }

 const selectProject=<select aria-label="Filtrar por projeto" value={project} onChange={e=>setProject(e.target.value)}><option value="">Todos os projetos</option>{board.projects.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select>;
 const taskTable=<TaskTable resetKey={JSON.stringify(currentFilter)+profileName} tasks={tasks} projectName={projectName} taskHours={taskHours} onEdit={task=>setModal({kind:'task',task})}/>;
 return <div className={collapsed?'app collapsed':'app'} data-density={density} data-theme={settings.theme} data-mode={settings.appearance}><AppSidebar savedFilters={null} page={page} boardName={settings.board_name} profileName={profileName} taskCount={board.tasks.length} labels={board.labels} priority={priority} status={status} labelFilter={labelFilter} onPage={setPage} onCustomize={()=>{setSettingsError('');setSettingsOpen(true)}} onProfile={()=>{setProfileError('');setProfileOpen(true)}} onPriority={setPriority} onStatus={setStatus} onLabel={setLabelFilter} onClear={()=>{setPriority('');setStatus('');setProject('');setLabelFilter('');setQuery('');setAssigneeFilter('');setSpecialFilter('')}} initials={initials}/><div className="main"><AppHeader activity={<SyncActivity compact onOpen={()=>setPage('Sincronizações')} onChanged={refresh}/>} onFilters={()=>setFiltersOpen(true)} filterCount={Object.values(currentFilter).filter(Boolean).length} page={page} query={query} profileName={profileName} alertCount={deadlineAlerts.length} collapsed={collapsed} initials={initials} onQuery={setQuery} onToggle={()=>setCollapsed(!collapsed)} onNotifications={()=>setNotificationsOpen(true)} onProfile={()=>{setProfileError('');setProfileOpen(true)}}/><main><FeedbackToast/>{Object.values(currentFilter).some(Boolean)&&<div className="active-filter-chips" aria-label="Filtros de tarefas ativos">{Object.entries(currentFilter).filter(([,value])=>value).map(([key,value])=>{const names:Record<string,string>={query:`Busca: ${value}`,project:board.projects.find(p=>String(p.id)===value)?.name||value,priority:priorities[value]||value,status:statuses[value]||value,labelFilter:board.labels.find(l=>String(l.id)===value)?.name||value,assigneeFilter:`Responsável: ${value}`,specialFilter:{mine:'Minhas tarefas',overdue:'Atrasadas',pending_runrun:'Horas Runrun.it',pending_jira:'Horas Jira'}[value]||value};return <button key={key} aria-label={`Remover filtro ${names[key]}`} onClick={()=>applyFilter({...currentFilter,[key]:''})}>{names[key]}<X size={12}/></button>})}</div>}{filtersOpen&&<FilterPanel board={board} filter={currentFilter} onChange={applyFilter} onClose={()=>setFiltersOpen(false)}/>}<div className="page-heading"><div><div className="eyebrow">VISÃO GERAL DO WORKSPACE</div><h1>{page==='Dashboard'?'Tudo sob controle.':page}</h1><p>{page==='Dashboard'?'Seus projetos, prioridades e próximos passos em um só lugar.':page==='Arquivados'?'Itens guardados, preservados e prontos para restaurar.':page==='Integrações'?'Conecte seu quadro a outros serviços.':'Organize seu trabalho e acompanhe cada etapa.'}</p></div>{page!=='Arquivados'&&page!=='Relatórios'&&page!=='Integrações'&&page!=='Sincronizações'&&page!=='Revisão diária'&&<button className="primary" onClick={()=>page==='Projetos'?setModal({kind:'project'}):page==='Horas registradas'?setModal({kind:'hours'}):page==='Relatórios'?void exportReport():page==='Etiquetas'?setModal({kind:'label'}):newTask()} disabled={loading || (page==='Horas registradas'&&!board.tasks.length) || (page==='Relatórios'&&!reportEntries.length)}>{page==='Relatórios'?<Download size={16}/>:<Plus size={16}/>} {page==='Projetos'?'Novo projeto':page==='Horas registradas'?'Registrar horas':page==='Relatórios'?'Exportar CSV':page==='Etiquetas'?'Nova etiqueta':'Nova tarefa'}</button>}</div>{updateInfo.status==='ok'&&updateInfo.available&&<div className="update-banner"><div><strong>Nova versão {updateInfo.latest_version} disponível</strong><span>Atualize o aplicativo para receber as melhorias mais recentes.</span></div>{updateInfo.download_ready?<button className="primary" onClick={()=>void installUpdate()}><Download size={15}/> Baixar e instalar</button>:updateInfo.release_url&&<button onClick={()=>window.open(updateInfo.release_url,'_blank')}><ExternalLink size={15}/> Abrir no GitHub</button>}</div>}{error&&<div role="alert" className="error">{error}<button onClick={()=>void refresh()}>Tentar novamente</button></div>}{loading?<div className="empty">Carregando seu workspace…</div>:<>
 {(page==='Dashboard')&&<>{deadlineAlerts.length>0&&<button className="deadline-banner" onClick={()=>setNotificationsOpen(true)}><span className="deadline-banner-icon"><BellRing size={18}/></span><span><strong>{deadlineAlerts.length} {deadlineAlerts.length===1?'prazo precisa':'prazos precisam'} da sua atenção</strong><small>{deadlineAlerts.filter(item=>item.kind==='overdue').length?`${deadlineAlerts.filter(item=>item.kind==='overdue').length} em atraso · `:''}Clique para ver os detalhes.</small></span><ChevronRight size={17}/></button>}<div className="dashboard-customize"><button className="secondary" onClick={()=>setSettingsOpen(true)}>Personalizar Dashboard</button></div><div className="stats">{[
 ['Projetos ativos',new Set(tasks.filter(t=>t.status!=='done').map(t=>t.project_id)).size,FolderKanban,'blue','Com tarefas em aberto'],['Concluídas',done,CircleCheck,'green','Tarefas finalizadas'],['Em andamento',tasks.filter(t=>t.status==='doing').length,Play,'amber','Trabalho em progresso'],['Em aguardo',tasks.filter(t=>t.status==='waiting').length,Clock3,'purple','Aguardando próximo passo'],['Horas registradas',formatDuration(totalHours),Clock3,'blue','Total nas tarefas filtradas'],['Atrasadas',overdue,AlertTriangle,'red','Tarefas fora do prazo']
 ].filter(([label])=>!dashboardHidden.includes(String(label))).sort((a,b)=>{const rank=(name:string)=>dashboardOrder.includes(name)?dashboardOrder.indexOf(name):dashboardOrder.length+widgets.indexOf(name);return rank(String(a[0]))-rank(String(b[0]))}).map(([label,value,Icon,tone,caption])=>{const I=Icon as typeof Clock3;return <section className="stat" key={String(label)}><div className="stat-top"><span>{String(label)}</span><div className={'stat-icon '+tone}><I size={17}/></div></div><strong>{String(value)}</strong><small>{String(caption)}</small></section>})}</div><div className="charts"><DashboardWidget name="Tarefas por prioridade"><section className="panel"><div className="section-heading"><h3>Tarefas por prioridade</h3><span className="subtle">Visão atual</span></div><div className="priority-chart"><div className="donut" style={{background:tasks.length?`conic-gradient(${Object.keys(priorities).map((p,i,arr)=>{const start=arr.slice(0,i).reduce((s,k)=>s+tasks.filter(t=>t.priority===k).length,0)/tasks.length*100;const end=start+tasks.filter(t=>t.priority===p).length/tasks.length*100;return `${colors[i]} ${start}% ${end}%`}).join(',')})`:'#eef1f4'}}><div><strong>{tasks.length}</strong><span>tarefas</span></div></div><div className="legend">{Object.entries(priorities).map(([k,v],i)=><div key={k}><span style={{background:colors[i]}}/>{v}<strong>{tasks.filter(t=>t.priority===k).length}</strong></div>)}</div></div></section></DashboardWidget><DashboardWidget name="Horas por projeto"><section className="panel"><div className="section-heading"><h3>Horas por projeto</h3><Clock3 size={16}/></div><div className="bars">{board.projects.filter(p=>(!project||p.id===Number(project))&&tasks.some(t=>t.project_id===p.id)).slice(0,5).map(p=>{const hours=tasks.filter(t=>t.project_id===p.id).reduce((s,t)=>s+taskHours(t.id),0);return <div className="bar-column" key={p.id}><span>{formatDuration(hours)}</span><div style={{height:Math.max(3,hours/Math.max(totalHours,1)*110)}}/><small title={p.name}>{p.name}</small></div>})}{!tasks.length&&<p className="subtle">Registre horas para acompanhar seus projetos.</p>}</div></section></DashboardWidget><DashboardWidget name="Progresso do trabalho"><section className="panel progress-panel"><div className="section-heading"><h3>Progresso do trabalho</h3><ArrowUpRight size={17}/></div><div className="progress-number">{tasks.length?Math.round(done/tasks.length*100):0}<span>%</span><small>das tarefas concluídas</small></div><div className="progress-track"><div style={{width:`${tasks.length?done/tasks.length*100:0}%`}}/></div><div className="progress-summary"><span><i/>{done} concluídas</span><span>{tasks.length-done} em aberto</span></div></section></DashboardWidget></div></>}
 {(page==='Dashboard'||page==='Quadro Kanban')&&<section className="panel kanban-panel">
  <div className="section-heading"><div className="title-with-icon"><Columns3 size={18}/><h3>Quadro Kanban</h3><span className="subtle">{tasks.length} tarefas</span></div><div className="kanban-header-actions"><button onClick={()=>void openFloatingTimer()}><Clock3 size={14}/> Janela flutuante</button>{selectProject}</div></div>
  {!!board.active_timers.length&&<div className="timer-list">
   <strong className="timer-list-title"><Clock3 size={16}/> Cronômetros ({board.active_timers.length})</strong>
   {board.active_timers.map(timer=><div className={'timer-banner'+(timer.paused_at?' paused':'')} key={timer.task_id}>
    <div><strong>{board.tasks.find(t=>t.id===timer.task_id)?.title||'Tarefa'}</strong><span>{clockTime(timerSeconds(timer))}{timer.paused_at?' · Pausado':''}</span></div>
    <div className="timer-actions">
     {timer.paused_at?<button disabled={busy} onClick={()=>resumeTimer(timer.task_id)}><PlayCircle size={13}/> Retomar</button>:<button disabled={busy} onClick={()=>pauseTimer(timer.task_id)}><Pause size={13}/> Pausar</button>}
     <button disabled={busy} onClick={()=>stopTimer(timer.task_id)}><Square size={13}/> Parar e registrar</button>
     <button disabled={busy} onClick={()=>discardTimer(timer.task_id)}>Descartar</button>
    </div>
   </div>)}
  </div>}
  <div className="kanban">{Object.entries(statuses).map(([k,v])=><div className={'column '+k} key={k} onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();const t=board.tasks.find(t=>t.id===Number(e.dataTransfer.getData('text/plain')));if(t&&!busy)move(t,k)}}><div className="column-heading"><span className="status-dot"/>{v}<span className="count">{tasks.filter(t=>t.status===k).length}</span><button className="icon-button" aria-label={'Adicionar tarefa em '+v} onClick={()=>newTask(k)}><Plus size={14}/></button></div><ProgressiveTasks items={tasks.filter(t=>t.status===k)} step={5} resetKey={JSON.stringify(currentFilter)+profileName} label={v}>{visible=><div className="cards">{visible.map(t=><KanbanTaskCard key={t.id} task={t} projectName={projectName(t.project_id)} labels={board.labels} checklist={checklistForTask(t.id)} commentCount={commentsForTask(t.id).length} pending={pendingDependencies(t)} timer={timerForTask(t.id)} timerSeconds={timerForTask(t.id)?timerSeconds(timerForTask(t.id)!):0} busy={busy} onEdit={()=>setModal({kind:'task',task:t})} onHours={()=>setModal({kind:'hours',task:t})} onStart={()=>startTimer(t)} onPause={()=>pauseTimer(t.id)} onResume={()=>resumeTimer(t.id)} onStop={()=>stopTimer(t.id)}/>)}{!tasks.some(t=>t.status===k)&&<div className="column-empty">Arraste uma tarefa para cá</div>}</div>}</ProgressiveTasks><button className="add-task" onClick={()=>newTask(k)}><Plus size={14}/> Adicionar tarefa</button></div>)}</div>
 </section>}
 {(page==='Dashboard'||page==='Tarefas')&&<section className="panel tasks-panel"><div className="section-heading"><div><h3>{page==='Dashboard'?'Tarefas e próximos prazos':'Todas as tarefas'}</h3><p className="subtle">Acompanhe o que precisa da sua atenção.</p></div>{page==='Dashboard'?<button className="text-button link" onClick={()=>setPage('Tarefas')}>Ver todas as tarefas <ArrowUpRight size={14}/></button>:selectProject}</div>{taskTable}</section>}
 {page==='Projetos'&&<ProjectsPage board={board} query={query} setProject={setProject} setPage={setPage} setModal={setModal} mutate={mutate}/>}
 {page==='Calendário'&&<CalendarPage allTasks={board.tasks} busy={busy} onReschedule={async(task,date)=>{setBusy(true);try{await apiRequest('/tasks/'+task.id+'/deadline','PATCH',{due_date:date});await refresh()}finally{setBusy(false)}}} tasks={tasks} projects={board.projects} onEdit={task=>setModal({kind:'task',task})} onCreate={date=>newTask('todo',date)}/>}
 {page==='Etiquetas'&&<LabelsPage labels={board.labels} tasks={board.tasks} onCreate={()=>setModal({kind:'label'})} onEdit={label=>setModal({kind:'label',label})} onDelete={label=>{if(confirm('Excluir esta etiqueta? Ela será removida das tarefas.'))void mutate('/labels/'+label.id,'DELETE')}}/>}
 {page==='Horas registradas'&&<HoursPage entries={board.entries} tasks={[...board.tasks,...board.archived_tasks]} projects={[...board.projects,...board.archived_projects]} onEdit={entry=>setModal({kind:'hours',entry})} onDelete={entry=>{if(confirm('Excluir este registro de horas?'))void mutate('/entries/'+entry.id,'DELETE')}}/>}
 {page==='Relatórios'&&<ReportsPage entries={board.entries} tasks={board.tasks} projects={board.projects} from={reportFrom} to={reportTo} project={reportProject} onFrom={setReportFrom} onTo={setReportTo} onProject={setReportProject} onExportCsv={()=>void exportReport()} onExportPdf={()=>void exportPdfReport()}/>}
 {page==='Histórico'&&<HistoryPage history={board.history}/>}
 {page==='Revisão diária'&&<DailyTimeReview onEdit={entry=>setModal({kind:'hours',entry})} onTask={id=>{const task=board.tasks.find(t=>t.id===id);if(task)setModal({kind:'task',task})}} onChanged={refresh}/>}
 {page==='Sincronizações'&&<SyncCenter onTask={id=>{const task=board.tasks.find(t=>t.id===id);if(task)setModal({kind:'task',task})}} onSettings={()=>setPage('Integrações')} onChanged={refresh}/>}
 {page==='Integrações'&&<><JiraSettings onChanged={refresh}/><RunrunIntegrationPage onImported={refresh}/></>}
 {page==='Lixeira'&&<TrashPage onChanged={refresh}/>}
 {page==='Arquivados'&&<ArchivedPage board={board} busy={busy} projectName={projectName} mutate={mutate}/>} </>}<footer>Um passo de cada vez. Um projeto de cada vez.<span>{settings.board_name} © {new Date().getFullYear()}</span></footer></main></div>
 {modal&&<WorkspaceEditorModal key={`${modal.kind}-${modal.task?.id||modal.project?.id||modal.entry?.id||modal.label?.id||"new"}`} modal={modal} board={board} busy={busy} error={error} project={project} profileName={profileName} today={today} newTaskDate={newTaskDate} setModal={setModal} submit={submit} refresh={refresh} mutate={mutate} checklistForTask={checklistForTask} attachmentsForTask={attachmentsForTask} commentsForTask={commentsForTask} checklistDraft={checklistDraft} setChecklistDraft={setChecklistDraft} commentDraft={commentDraft} setCommentDraft={setCommentDraft} addChecklistItem={addChecklistItem} updateChecklistItem={updateChecklistItem} removeChecklistItem={removeChecklistItem} addAttachment={addAttachment} openAttachment={openAttachment} removeAttachment={removeAttachment} addComment={addComment} removeComment={removeComment}/>}
 {notificationsOpen&&<ModalFrame labelledBy="notifications-title" onClose={()=>setNotificationsOpen(false)}><section className="modal deadline-modal" ><div className="section-heading"><div><h2 id="notifications-title">Avisos de prazo</h2><p className="subtle">Tarefas vencidas ou com prazo nos próximos três dias.</p></div><button className="icon-button" aria-label="Fechar" onClick={()=>setNotificationsOpen(false)}><X size={20}/></button></div>{deadlineAlerts.length?deadlineAlerts.map(alert=><button className={'deadline-row '+alert.kind} key={alert.task.id} onClick={()=>{setNotificationsOpen(false);setModal({kind:'task',task:alert.task})}}><span className="deadline-status"><AlertTriangle size={15}/></span><span><strong>{alert.task.title}</strong><small>{projectName(alert.task.project_id)} · {fmt(alert.task.due_date)}</small></span><b>{deadlineLabel(alert.days)}</b><ChevronRight size={15}/></button>):<div className="empty"><CircleCheck size={28}/><h3>Nenhum prazo próximo</h3><p>As tarefas concluídas e sem prazo não geram avisos.</p></div>}</section></ModalFrame>} <ProfileModal open={profileOpen} name={profileName} busy={profileBusy} error={profileError} onClose={()=>setProfileOpen(false)} onSubmit={saveProfile}/>
 <SettingsModal open={settingsOpen} settings={settings} busy={settingsBusy} error={settingsError} update={updateInfo} onClose={()=>setSettingsOpen(false)} onSubmit={saveSettings} onBackup={()=>void exportBackup()} onRestore={()=>void importBackup()} onCheckUpdate={()=>void checkForUpdate()} onInstallUpdate={()=>void installUpdate()}/>
 </div>
}
