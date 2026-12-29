import FeedbackToast from './FeedbackToast';
import FilterPanel from './FilterPanel';
import ProgressiveTasks from './ProgressiveTasks';
import SavedFiltersPanel from './SavedFiltersPanel';
import { matchesTaskFilter } from './taskFilters';
import ModalFrame from './ModalFrame';
import { useInterfacePreference } from './InterfacePreferences';
import TimerDesk from './TimerDesk';
import ArchivedPage from './ArchivedPage';
import ProjectsPage from './ProjectsPage';
import TaskTable from './TaskTable';
import WorkspaceEditorModal, { type EditorState } from './WorkspaceEditorModal';
import { HoursPage, deleteEntryQuestion } from './ActivityPages';
import { formatDuration, durationFromParts } from './duration';
import AppSidebar, { areas, pageAlias } from './AppSidebar';
import TodayPage from './TodayPage';
import JiraOverview, { type JiraRefreshResult } from './JiraOverview';
import JiraTaskSearch from './JiraTaskSearch';
import AppHeader from './AppHeader';
import ReleaseNotesDialog from './ReleaseNotesDialog';
import { changelogBetween, compareVersions } from './releaseNotes';
import changelog from '../../CHANGELOG.md?raw';
import CommandPalette, { type Command } from './CommandPalette';
import { apiRequest } from './api';
import { chooseJiraStatus } from './JiraStatusField';
import { ProfileModal, SettingsModal, type UpdateInfo } from './WorkspaceModals';
import { filterReportEntries, reportComparisons, reportCsv, reportDailyHours, reportOverdueTasks } from './report';
import { getDeadlineAlerts } from './deadlines';
import KanbanTaskCard from './KanbanTaskCard';
import { chartColors as colors, clockTime, deadlineLabel, defaultSettings, emptyBoard as empty, formatDate as fmt, initials, priorities, recurrences, statuses,APP_NAME} from './boardConfig';
import type { ActiveTimer, Attachment as TaskAttachment, Board, BoardLabel, ChecklistItem, Entry, Project, Settings, Task, TaskComment } from './types';
import { Fragment, lazy, Suspense, useCallback, useEffect, useState, type FormEvent, type ReactNode } from 'react';
import useBoardIndex from './useBoardIndex';
import useTimerSync from './useTimerSync';
import useShortcuts, { shortcutList } from './useShortcuts';
import { apiUpload } from './api';
import { publishTimerPalette, readTimerPalette } from './timerPalette';
// Pages that are rarely opened load on demand, so the first screen starts faster.
const DailyTimeReview=lazy(()=>import('./DailyTimeReview'));
const SyncCenter=lazy(()=>import('./SyncCenter'));
const JiraSettings=lazy(()=>import('./JiraIntegration').then(module=>({default:module.JiraSettings})));
const TrashPage=lazy(()=>import('./TrashPage'));
const ReportsPage=lazy(()=>import('./ReportsPage'));
const onDemand=(content:ReactNode)=><Suspense fallback={<div className="panel" role="status">Carregando…</div>}>{content}</Suspense>;
const taskTitleOrder = new Intl.Collator('pt-BR', { sensitivity: 'base', numeric: true });
import { FolderKanban, Columns3, ListTodo, Clock3, History, Plus, ArrowUpRight, ChevronRight, X, Trash2, Pencil, Check, CircleCheck, Play, PlayCircle, Pause, Square, AlertTriangle, Download, Upload, Archive, ArchiveRestore, BellRing, MessageSquare, Paperclip, ExternalLink, Tags, Repeat2 } from 'lucide-react';
type NativeApi={save_csv?:(name:string,content:string)=>Promise<boolean>;save_pdf?:(name:string,content:string)=>Promise<boolean>;show_timer?:(background?:string)=>Promise<boolean>;save_backup?:(name:string,content:string)=>Promise<boolean>;load_backup?:()=>Promise<string|null>;open_attachment?:(storedName:string)=>Promise<boolean>;check_update?:()=>Promise<UpdateInfo>;install_update?:(url:string,version:string,digest:string)=>Promise<UpdateInfo>};
const nativeApi=()=>(window as Window & {pywebview?:{api?:NativeApi}}).pywebview?.api;
export default function App(){
 const [board,setBoard]=useState<Board>(empty),[storedPage,setRawPage]=useInterfacePreference('page'),[query,setQuery]=useInterfacePreference('query'),[project,setProject]=useInterfacePreference('project'),[priority,setPriority]=useInterfacePreference('priority'),[status,setStatus]=useInterfacePreference('status'),[labelFilter,setLabelFilter]=useInterfacePreference('labelFilter'),[modal,setModal]=useState<EditorState|null>(null),[error,setError]=useState(''),[loading,setLoading]=useState(true),[busy,setBusy]=useState(false),[collapsed,setCollapsed]=useInterfacePreference('collapsed');
 const page=pageAlias[storedPage]??storedPage;
 const [assigneeFilter,setAssigneeFilter]=useInterfacePreference('assigneeFilter'),[specialFilter,setSpecialFilter]=useInterfacePreference('specialFilter');
 const [filtersOpen,setFiltersOpen]=useState(false);
 const [jiraImportOpen,setJiraImportOpen]=useState(false);
 const [alphabeticalTasks,setAlphabeticalTasks]=useState(false);
  const [density]=useInterfacePreference('density');
  const [visualStyle]=useInterfacePreference('visualStyle');
 const currentFilter={query,project,priority,status,labelFilter,assigneeFilter,specialFilter};
 const applyFilter=(filter:typeof currentFilter)=>{setQuery(filter.query);setProject(filter.project);setPriority(filter.priority);setStatus(filter.status);setLabelFilter(filter.labelFilter);setAssigneeFilter(filter.assigneeFilter);setSpecialFilter(filter.specialFilter)};
 const [profileName,setProfileName]=useState(''),[profileOpen,setProfileOpen]=useState(false),[profileBusy,setProfileBusy]=useState(false),[profileError,setProfileError]=useState('');
 const [settings,setSettings]=useState<Settings>(defaultSettings),[settingsOpen,setSettingsOpen]=useState(false),[settingsBusy,setSettingsBusy]=useState(false),[settingsError,setSettingsError]=useState('');
 const [reportFrom,setReportFrom]=useState(''),[reportTo,setReportTo]=useState(''),[reportProject,setReportProject]=useState('');
 const [checklistDraft,setChecklistDraft]=useState('');
 const [commentDraft,setCommentDraft]=useState('');
 const [notificationsOpen,setNotificationsOpen]=useState(false);
 const [shortcutsOpen,setShortcutsOpen]=useState(false);
 const [paletteOpen,setPaletteOpen]=useState(false);
 const [jiraRefresh,setJiraRefresh]=useState<JiraRefreshResult|null>(null);
 const [linkTask,setLinkTask]=useState<Task|null>(null);
 const [newTaskDate,setNewTaskDate]=useState('');
 const [updateInfo,setUpdateInfo]=useState<UpdateInfo>({status:'idle'});
 const [lastSeenVersion,setLastSeenVersion]=useInterfacePreference('lastSeenVersion'),[dismissedUpdate,setDismissedUpdate]=useInterfacePreference('dismissedUpdate');
 const [releaseDialog,setReleaseDialog]=useState<{mode:'available'|'installed';version:string;markdown:string}|null>(null);
 // First start after an update: show what changed since the last version the person saw (once).
 useEffect(()=>{
  if(!lastSeenVersion){setLastSeenVersion(__APP_VERSION__);return}
  if(compareVersions(__APP_VERSION__,lastSeenVersion)>0)setReleaseDialog({mode:'installed',version:__APP_VERSION__,markdown:changelogBetween(changelog,lastSeenVersion,__APP_VERSION__)});
  // eslint-disable-next-line react-hooks/exhaustive-deps
 },[]);
 function closeReleaseDialog(){
  if(releaseDialog?.mode==='installed')setLastSeenVersion(__APP_VERSION__);
  else if(releaseDialog)setDismissedUpdate(releaseDialog.version);
  setReleaseDialog(null);
 }
 async function loadAll(){try{const [nextBoard,profile,nextSettings]=await Promise.all([apiRequest('/board'),apiRequest('/profile'),apiRequest('/settings')]);setBoard(nextBoard);setProfileName(profile.display_name);setSettings(nextSettings);document.title=APP_NAME;if(!profile.display_name)setProfileOpen(true);setError('')}catch{setError('Não foi possível conectar à API. Inicie o backend e tente novamente.')}finally{setLoading(false)}}
 // After a change only the board can differ: profile and settings have their own save flows.
 const refresh=useCallback(async()=>{try{setBoard(await apiRequest('/board'));setError('')}catch{setError('Não foi possível conectar à API. Inicie o backend e tente novamente.')}},[]);
 useEffect(()=>{void loadAll()},[]);
 useEffect(()=>{void checkForUpdate(false)},[]);
 // Bring Jira changes (status of tasks and epic projects included) on start and every 15 minutes while open.
 // Turned off on the Jira page ("Sincronizar automaticamente"); the preference is read again on every run.
 useEffect(()=>{
  if(loading)return;
  let active=true,running=false;
  const sync=async()=>{if(running)return;running=true;try{
   const status=await apiRequest('/integrations/jira',undefined,undefined,{quiet:true});if(!status?.configured)return;
   const prefs=await apiRequest('/integrations/jira/preferences',undefined,undefined,{quiet:true});if(prefs?.refresh_on_open===false)return;
   const result:JiraRefreshResult=await apiRequest('/integrations/jira/refresh','POST',{},{quiet:true});
   if(!active)return;setJiraRefresh(result);if(result.updated||result.projects_updated)await refresh();
  }catch{/* Offline or not configured: the Jira page offers a manual sync. */}finally{running=false}};
  void sync();
  const timer=window.setInterval(()=>void sync(),15*60*1000);
  return()=>{active=false;window.clearInterval(timer)};
  // eslint-disable-next-line react-hooks/exhaustive-deps
 },[loading]);
 useEffect(()=>{
  if(loading)return;
  let saved:unknown;
  try{saved=JSON.parse(localStorage.getItem('kanban-card-order')||'null')}catch{saved=null}
  if(!Array.isArray(saved)){return}
  const known=new Set(board.tasks.map(task=>task.id));
  const ids=saved.filter((id):id is number=>Number.isInteger(id)&&known.has(id));
  const done=()=>{try{localStorage.removeItem('kanban-card-order')}catch{/* storage unavailable */}};
  if(!ids.length){done();return}
  void apiRequest('/tasks/order','PUT',{task_ids:[...ids,...board.tasks.map(task=>task.id).filter(id=>!ids.includes(id))]}).then(()=>{done();return refresh()}).catch(()=>{/* retried on next start */});
  // eslint-disable-next-line react-hooks/exhaustive-deps
 },[loading]);
 useTimerSync(board,setBoard,loading||busy);
 useEffect(()=>{if(loading)return;if(project&&!board.projects.some(item=>String(item.id)===project))setProject('');if(labelFilter&&!board.labels.some(item=>String(item.id)===labelFilter))setLabelFilter('')},[loading,board.projects,board.labels,project,labelFilter]);
 useEffect(()=>{if(specialFilter==='pending_runrun')setSpecialFilter('')},[specialFilter,setSpecialFilter]);
 useEffect(()=>{setChecklistDraft('');setCommentDraft('')},[modal?.task?.id]);
 const setPage=(next:string)=>{if(next===page)return;const reduced=typeof window.matchMedia==='function'&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;const transition=(document as Document&{startViewTransition?:(update:()=>void)=>unknown}).startViewTransition;if(!reduced&&transition)transition.call(document,()=>setRawPage(next));else setRawPage(next)};
 const taskArea=page==='Tarefas'||page==='Quadro Kanban';
 const hoursArea=page==='Horas registradas'||page==='Revisão diária';
 const projectsArea=page==='Projetos'||page==='Relatórios';
 const jiraArea=page==='Integrações'||page==='Sincronizações';
 useEffect(()=>{const stage=document.querySelector<HTMLElement>('.main>main');if(!stage)return;stage.classList.remove('page-arriving');const frame=requestAnimationFrame(()=>stage.classList.add('page-arriving'));const timer=window.setTimeout(()=>stage.classList.remove('page-arriving'),720);return()=>{cancelAnimationFrame(frame);window.clearTimeout(timer)}},[page]);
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
  const theme=String(data.get('theme')) as Settings['theme'];
  const appearance=String(data.get('appearance')) as Settings['appearance'];
  const notifications_enabled=data.get('notifications_enabled')==='on';
  const wip_limit=Math.max(0,Math.min(50,Math.round(Number(data.get('wip_limit'))||0)));
  const timer_reminder_hours=Math.max(0,Math.min(24,Math.round(Number(data.get('timer_reminder_hours'))||0)));
  setSettingsBusy(true);setSettingsError('');
  try{const saved=await apiRequest('/settings','PUT',{theme,appearance,notifications_enabled,wip_limit,timer_reminder_hours});setSettings(saved);document.title=APP_NAME;setSettingsOpen(false)}
  catch(e){setSettingsError((e as Error).message)}finally{setSettingsBusy(false)}
 }
 /** Runs a change and reloads the board. Resolves false (after showing the error) when the change was refused. */
 async function mutate(path:string,method:string,body?:unknown){setBusy(true);try{await apiRequest(path,method,body);await refresh();setModal(null);return true}catch(e){setError((e as Error).message);return false}finally{setBusy(false)}}
 const today=new Date().toLocaleDateString('en-CA');
 const tasks=board.tasks.filter(t=>matchesTaskFilter(t,board,currentFilter,profileName,today));
 if(alphabeticalTasks)tasks.sort((a,b)=>taskTitleOrder.compare(a.title,b.title));
 const index=useBoardIndex(board);
 const jiraPendingEntries=board.entries.filter(entry=>index.tasksById.get(entry.task_id)?.jira&&(!entry.jira_state||['pending','failed'].includes(entry.jira_state)));
 const jiraPending=jiraPendingEntries.length,jiraPendingHours=jiraPendingEntries.reduce((sum,entry)=>sum+entry.hours,0);
 // Projects that work with Jira: their unlinked cards offer a quick link (personal boards stay clean).
 const jiraProjects=new Set(board.tasks.filter(task=>task.jira).map(task=>task.project_id));
 const wipLimit=settings.wip_limit||0;
 const doingCount=board.tasks.filter(task=>task.status==='doing').length;
 const wipExceeded=wipLimit>0&&doingCount>wipLimit;
 const taskHours=(id:number)=>index.hoursByTask.get(id)||0;
 const totalHours=tasks.reduce((s,t)=>s+taskHours(t.id),0);
 const deadlineAlerts=getDeadlineAlerts(board.tasks,today);
 const overdue=tasks.filter(t=>t.due_date&&t.due_date<today&&t.status!=='done').length;
 const done=tasks.filter(t=>t.status==='done').length;
 const noItems:never[]=[];
 const projectName=(id:number)=>index.projectsById.get(id)?.name||'Projeto';
 const timerForTask=(taskId:number)=>index.timersByTask.get(taskId);
 const checklistForTask=(taskId:number)=>index.checklistByTask.get(taskId)||noItems;
 const commentsForTask=(taskId:number)=>index.commentsByTask.get(taskId)||noItems;
 const attachmentsForTask=(taskId:number)=>index.attachmentsByTask.get(taskId)||noItems;
 const pendingDependencies=(task:Task)=>task.dependency_ids.map(id=>index.tasksById.get(id)).filter(item=>item&&item.status!=='done') as Task[];
 function newTask(s='todo',dueDate=''){if(!board.projects.length){setModal({kind:'project'});return}setNewTaskDate(dueDate);setModal({kind:'task',status:s})}
 async function move(t:Task,s:string){
  if(t.status===s)return;
  // Soft WIP limit: warn, but the decision stays with the user.
  if(s==='doing'&&wipLimit&&doingCount>=wipLimit&&!confirm(`A coluna Fazendo já tem ${doingCount} ${doingCount===1?'tarefa':'tarefas'} (limite: ${wipLimit}). Mover mesmo assim?`))return;
  // Optimistic: the card changes column at once; the server answer then confirms or reverts it.
  const previous=board;
  setBoard(current=>({...current,tasks:current.tasks.map(item=>item.id===t.id?{...item,status:s}:item)}));
  setError('');
  try{await apiRequest('/tasks/'+t.id,'PUT',{...t,status:s,due_date:t.due_date||null,recurrence_end:t.recurrence_end||null});await refresh();
   // The Jira status follows in the background; show it on the card when it lands.
   if(t.jira)window.setTimeout(()=>void refresh().catch(()=>{}),2500)}
  catch(e){setBoard(previous);setError((e as Error).message)}
 }
 // board.tasks arrives sorted by the saved position; this rank keeps that order inside each column.
 const cardRanks=new Map(board.tasks.map((task,position)=>[task.id,position]));
 async function reorderCard(source:number,target:number){
  if(source===target)return;
  const next=board.tasks.map(task=>task.id);
  const destination=next.indexOf(target);
  next.splice(next.indexOf(source),1);
  next.splice(destination,0,source);
  const byId=index.tasksById,previous=board;
  setBoard(current=>({...current,tasks:next.map(id=>byId.get(id)!).filter(Boolean)}));
  setAlphabeticalTasks(false);
  try{await apiRequest('/tasks/order','PUT',{task_ids:next})}
  catch(e){setBoard(previous);setError((e as Error).message)}
 }
 async function updateTimer(path:string,body?:{task_id:number}){
  setBusy(true);
  setError('');
  try{
   const timer:ActiveTimer=await apiRequest(path,'POST',body);
   setBoard(current=>{
    const exists=current.active_timers.some(item=>item.task_id===timer.task_id);
    const active_timers=exists?current.active_timers.map(item=>item.task_id===timer.task_id?{...item,...timer}:item):[...current.active_timers,timer];
    return {...current,active_timers};
   });
  }catch(e){setError((e as Error).message)}
  finally{setBusy(false)}
 }
 function startTimer(t:Task){void updateTimer('/timer/start',{task_id:t.id})}
 function pauseTimer(taskId:number){void updateTimer('/timer/'+taskId+'/pause')}
 function resumeTimer(taskId:number){void updateTimer('/timer/'+taskId+'/resume')}
 function stopTimer(taskId:number){void mutate('/timer/'+taskId+'/stop','POST')}
 function discardTimer(taskId:number){if(confirm('Descartar o tempo deste cronômetro sem registrar horas?'))void mutate('/timer/'+taskId,'DELETE')}
 useShortcuts({
  disabled:loading||Boolean(modal)||profileOpen||settingsOpen||notificationsOpen||shortcutsOpen||paletteOpen||Boolean(linkTask),
  onNewTask:()=>newTask(),
  onSearch:()=>document.querySelector<HTMLInputElement>('input[aria-label="Buscar projetos e tarefas"]')?.focus(),
  onHelp:()=>setShortcutsOpen(true),
  onPalette:()=>setPaletteOpen(true),
  onToggleTimer:id=>{const timer=timerForTask(id),task=index.tasksById.get(id);if(!timer){if(task)startTimer(task)}else if(timer.paused_at)resumeTimer(id);else pauseTimer(id)},
 });
 const pageLabels:Record<string,string>={'Revisão diária':'Fim do dia — revisar e enviar horas','Integrações':'Jira — conexão e conflitos','Sincronizações':'Jira — envios e status'};
 const paletteCommands=():Command[]=>[
  {id:'new-task',group:'Ações',label:'Nova tarefa',icon:<Plus size={15}/>,keywords:'criar adicionar',run:()=>newTask()},
  {id:'new-hours',group:'Ações',label:'Registrar horas',icon:<Clock3 size={15}/>,keywords:'lançar apontar tempo',run:()=>{if(board.tasks.length)setModal({kind:'hours'})}},
  {id:'new-project',group:'Ações',label:'Novo projeto',icon:<FolderKanban size={15}/>,keywords:'criar quadro pessoal',run:()=>setModal({kind:'project'})},
  {id:'shortcuts',group:'Ações',label:'Atalhos de teclado',icon:<ListTodo size={15}/>,run:()=>setShortcutsOpen(true)},
  ...[...areas.flatMap(area=>area.pages.map(name=>({name,area:area.name}))),{name:'Arquivados',area:'Configurações'},{name:'Lixeira',area:'Configurações'}].map(({name,area}):Command=>({id:'page-'+name,group:'Páginas',label:pageLabels[name]||name,hint:area!==name?area:undefined,icon:<ArrowUpRight size={15}/>,keywords:name,run:()=>setPage(name)})),
  ...board.tasks.filter(task=>task.status!=='done').concat(board.tasks.filter(task=>task.status==='done')).map((task):Command=>({id:'task-'+task.id,group:'Tarefas',label:task.title,hint:`${projectName(task.project_id)} · ${statuses[task.status]||task.status}`,keywords:task.jira?.issue_key||'',icon:<Columns3 size={15}/>,run:()=>setModal({kind:'task',task})})),
  ...board.projects.map((item):Command=>({id:'project-'+item.id,group:'Projetos',label:item.name,hint:'Abrir quadro',icon:<FolderKanban size={15}/>,run:()=>{setProject(String(item.id));setPage('Quadro Kanban')}})),
 ];
 const reportEntries=filterReportEntries(board.entries,board.tasks,reportFrom,reportTo,reportProject);
 async function exportReport(){
  const content=reportCsv(reportEntries,board.tasks,board.projects);
  const filename=`relatorio-${new Date().toLocaleDateString('en-CA')}.csv`;
  const native=nativeApi();
  if(native?.save_csv){try{await native.save_csv(filename,content)}catch{setError('Não foi possível salvar o relatório.')}return;}
  const link=document.createElement('a');link.href=URL.createObjectURL(new Blob(['\ufeff'+content],{type:'text/csv;charset=utf-8'}));link.download=filename;link.click();URL.revokeObjectURL(link.href);
 }
 // The pinned timer bar runs in its own window: it follows the theme, mode and visual style published here.
 useEffect(()=>{const frame=requestAnimationFrame(()=>{const app=document.querySelector('.app');if(app)publishTimerPalette(readTimerPalette(app,settings.appearance))});return()=>cancelAnimationFrame(frame)},[settings.theme,settings.appearance,visualStyle]);
 async function openFloatingTimer(){
  const native=nativeApi();
  const app=document.querySelector('.app');
  const palette=app?readTimerPalette(app,settings.appearance):null;
  if(palette)publishTimerPalette(palette);
  if(native?.show_timer){try{await native.show_timer(palette?.surface||'')}catch{setError('Não foi possível abrir o cronômetro fixo.')}return;}
  window.open('/timer','project-board-timers','width=520,height=56');
 }
 async function checkForUpdate(manual=true){
  const native=nativeApi();if(!native?.check_update){if(manual)setUpdateInfo({status:'error',message:'A verificação está disponível no aplicativo para Windows.'});return}
  setUpdateInfo(previous=>({status:'checking',current_version:previous.current_version}));
  try{
   const result:UpdateInfo=await native.check_update();setUpdateInfo(result);
   // On start, a new installable version opens its summary once (until the person chooses "Depois" for that version).
   if(!manual&&result.available&&result.download_ready&&result.latest_version&&result.latest_version!==dismissedUpdate)setReleaseDialog(current=>current||{mode:'available',version:result.latest_version!,markdown:result.notes||''});
  }catch{setUpdateInfo({status:'error',message:'Não foi possível consultar novas versões agora.'})}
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
  const payload={title:`${APP_NAME} · Relatório`,generated_at:new Date().toLocaleString('pt-BR'),filters:{period:`${reportFrom||'Início'} até ${reportTo||'Hoje'}`,project:board.projects.find(item=>String(item.id)===reportProject)?.name||'Todos os projetos'},summary:[['Tempo realizado',formatDuration(total)],['Tempo estimado',formatDuration(estimated)],['Diferença',signed(total-estimated)],['Tarefas atrasadas',String(overdueTasks.length)]],comparisons:comparisons.map(item=>[item.title,item.project,formatDuration(item.estimated),formatDuration(item.actual),signed(item.difference)]),overdue:overdueTasks.map(item=>[item.title,item.project,new Date(item.due_date+'T12:00:00').toLocaleDateString('pt-BR'),String(item.days)]),productivity:daily.map(item=>[new Date(item.day+'T12:00:00').toLocaleDateString('pt-BR'),formatDuration(item.hours)]),entries:reportEntries.map(entry=>[new Date(entry.created_at).toLocaleDateString('pt-BR'),board.projects.find(item=>item.id===board.tasks.find(task=>task.id===entry.task_id)?.project_id)?.name||'Removido',entry.task_title,entry.note||'',formatDuration(entry.hours)])};
  const native=nativeApi();if(native?.save_pdf){try{await native.save_pdf(`relatorio-${new Date().toLocaleDateString('en-CA')}.pdf`,JSON.stringify(payload))}catch{setError('Não foi possível salvar o relatório em PDF.')}return}window.print();
 }
 async function exportBackup(){
  setSettingsBusy(true);setSettingsError('');
  try{
   const backup=await apiRequest('/backup');
   const content=JSON.stringify(backup,null,2);
   const filename=`joao-runit-backup-${new Date().toLocaleDateString('en-CA')}.json`;
   const native=nativeApi();
   if(native?.save_backup){await native.save_backup(filename,content);return;}
   const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([content],{type:'application/json'}));link.download=filename;link.click();URL.revokeObjectURL(link.href);
  }catch(e){setSettingsError((e as Error).message||'Não foi possível criar o backup.')}finally{setSettingsBusy(false)}
 }
 async function applyBackup(content:string){
  let backup:unknown;
  try{backup=JSON.parse(content)}catch{throw new Error('O arquivo selecionado não contém um backup JSON válido.')}
  if(!confirm('Restaurar este backup? Os dados atuais serão substituídos pelos dados do arquivo.'))return;
  await apiRequest('/backup/restore','POST',backup);await loadAll();setSettingsOpen(false);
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
  try{await apiUpload('/tasks/'+taskId+'/attachments/upload',file,file.name);await refresh()}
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
  const {jira_status_id,...d}=Object.fromEntries(new FormData(e.currentTarget));
  // A Jira status picked in the form goes first, for the column being saved; the save then finds Jira already there.
  const jiraTarget=modal?.kind==='project'&&modal.project?.jira?['project',modal.project.id] as const:modal?.kind==='task'&&modal.task?.jira?['task',modal.task.id] as const:null;
  if(jiraTarget&&jira_status_id){
   setBusy(true);setError('');
   try{await chooseJiraStatus(jiraTarget[0],jiraTarget[1],String(jira_status_id),String(d.status))}
   catch(err){setError((err as Error).message);setBusy(false);return}
   setBusy(false);
  }
  if(modal?.kind==='project'){
   await mutate('/projects'+(modal.project?'/'+modal.project.id:''),modal.project?'PUT':'POST',{...d,start_date:d.start_date||null,due_date:d.due_date||null});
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
 const taskTable=<TaskTable onJiraChanged={refresh} busy={busy} onStart={startTimer} onHours={task=>setModal({kind:'hours',task})} hasTimer={id=>Boolean(timerForTask(id))} resetKey={JSON.stringify(currentFilter)+profileName} tasks={tasks} projectName={projectName} taskHours={taskHours} onEdit={task=>setModal({kind:'task',task})}/>;
 return <div className={collapsed?'app collapsed':'app'} data-density={density} data-style={visualStyle} data-theme={settings.theme} data-mode={settings.appearance}><AppSidebar jiraPending={jiraPending} savedFilters={null} page={page} boardName={APP_NAME} profileName={profileName} taskCount={board.tasks.length} labels={board.labels} priority={priority} status={status} labelFilter={labelFilter} onPage={setPage} onCustomize={()=>{setSettingsError('');setSettingsOpen(true)}} onProfile={()=>{setProfileError('');setProfileOpen(true)}} onPriority={setPriority} onStatus={setStatus} onLabel={setLabelFilter} onClear={()=>{setPriority('');setStatus('');setProject('');setLabelFilter('');setQuery('');setAssigneeFilter('');setSpecialFilter('')}} initials={initials}/><div className="main"><AppHeader timers={<TimerDesk reminderHours={settings.timer_reminder_hours??3} timers={board.active_timers} tasks={board.tasks} busy={busy} onPause={pauseTimer} onResume={resumeTimer} onStop={stopTimer} onDiscard={discardTimer} onFloat={()=>void openFloatingTimer()}/>} onFilters={()=>setFiltersOpen(true)} filterCount={Object.values(currentFilter).filter(Boolean).length} page={taskArea?'Tarefas':hoursArea?'Horas':page} query={query} profileName={profileName} alertCount={deadlineAlerts.length} collapsed={collapsed} initials={initials} onQuery={setQuery} onToggle={()=>setCollapsed(!collapsed)} onNotifications={()=>setNotificationsOpen(true)} onProfile={()=>{setProfileError('');setProfileOpen(true)}} onPalette={()=>setPaletteOpen(true)}/><main><FeedbackToast/>{Object.values(currentFilter).some(Boolean)&&<div className="active-filter-chips" aria-label="Filtros de tarefas ativos">{Object.entries(currentFilter).filter(([,value])=>value).map(([key,value])=>{const names:Record<string,string>={query:`Busca: ${value}`,project:board.projects.find(p=>String(p.id)===value)?.name||value,priority:priorities[value]||value,status:statuses[value]||value,labelFilter:board.labels.find(l=>String(l.id)===value)?.name||value,assigneeFilter:`Responsável: ${value}`,specialFilter:{mine:'Minhas tarefas',overdue:'Atrasadas',pending_runrun:'Horas Runrun.it',pending_jira:'Horas Jira'}[value]||value};return <button key={key} aria-label={`Remover filtro ${names[key]}`} onClick={()=>applyFilter({...currentFilter,[key]:''})}>{names[key]}<X size={12}/></button>})}</div>}{filtersOpen&&<FilterPanel alphabetical={alphabeticalTasks} onAlphabeticalChange={setAlphabeticalTasks} board={board} filter={currentFilter} onChange={applyFilter} onClose={()=>setFiltersOpen(false)}/>}<div className="page-heading"><div><h1>{taskArea?'Tarefas':hoursArea?'Horas':projectsArea?'Projetos':jiraArea?'Jira':page}</h1><p>{page==='Hoje'?'O que está em andamento, as horas do dia e o que falta enviar ao Jira.':hoursArea?'Lance, revise e envie as horas ao Jira.':projectsArea?'Status, prazos e horas de cada projeto, do Jira ou pessoais.':page==='Arquivados'?'Itens guardados, preservados e prontos para restaurar.':jiraArea?'Conexão, importação, status e envios em um só lugar.':'Organize seu trabalho e acompanhe cada etapa.'}</p></div><div className="workspace-page-actions">{page==='Projetos'&&<button type="button" onClick={()=>setJiraImportOpen(true)}>Importar do Jira</button>}{page!=='Arquivados'&&page!=='Relatórios'&&page!=='Integrações'&&page!=='Sincronizações'&&<button className="primary" onClick={()=>page==='Projetos'?setModal({kind:'project'}):hoursArea?setModal({kind:'hours'}):page==='Relatórios'?void exportReport():page==='Etiquetas'?setModal({kind:'label'}):newTask()} disabled={loading || (hoursArea&&!board.tasks.length) || (page==='Relatórios'&&!reportEntries.length)}>{page==='Relatórios'?<Download size={16}/>:<Plus size={16}/>} {page==='Projetos'?'Novo projeto':hoursArea?'Registrar horas':page==='Relatórios'?'Exportar CSV':page==='Etiquetas'?'Nova etiqueta':'Nova tarefa'}</button>}</div></div>{updateInfo.status==='ok'&&updateInfo.available&&<div className="update-banner"><div><strong>Nova versão {updateInfo.latest_version} disponível</strong><span>Atualize o aplicativo para receber as melhorias mais recentes.</span></div>{updateInfo.download_ready?<button className="primary" onClick={()=>void installUpdate()}><Download size={15}/> Baixar e instalar</button>:updateInfo.release_url&&<button onClick={()=>window.open(updateInfo.release_url,'_blank')}><ExternalLink size={15}/> Abrir no GitHub</button>}</div>}{error&&<div role="alert" className="error">{error}<button onClick={()=>void refresh()}>Tentar novamente</button></div>}{loading?<div className="empty">Carregando seu workspace…</div>:<>
 {page==='Hoje'&&<TodayPage jiraConflicts={jiraRefresh?.conflicts.length||0} board={board} today={today} alertCount={deadlineAlerts.length} overdueCount={deadlineAlerts.filter(item=>item.kind==='overdue').length} busy={busy} projectName={projectName} taskHours={taskHours} hasTimer={id=>Boolean(timerForTask(id))} onStart={startTimer} onHours={task=>setModal({kind:'hours',task})} onEdit={task=>setModal({kind:'task',task})} onAlerts={()=>setNotificationsOpen(true)} onPage={setPage}/>}
 {taskArea&&<div className="workspace-view-switch" role="group" aria-label="Visão de tarefas">
  <button type="button" aria-pressed={page==='Quadro Kanban'} onClick={()=>setPage('Quadro Kanban')}>Quadro Kanban</button>
  <button type="button" aria-pressed={page==='Tarefas'} onClick={()=>setPage('Tarefas')}>Lista</button>
 </div>}
 {taskArea&&<div className="quick-filter-bar" role="group" aria-label="Filtros rápidos">{([['','Todas'],['mine','Minhas'],['overdue','Atrasadas'],['week','Vencem em 7 dias'],['pending_jira','Horas pendentes no Jira']] as const).map(([value,label])=><button type="button" key={value||'all'} aria-pressed={specialFilter===value} onClick={()=>setSpecialFilter(value)}>{label}</button>)}</div>}
 {projectsArea&&<div className="workspace-view-switch" role="group" aria-label="Visão de projetos">
  <button type="button" aria-pressed={page==='Projetos'} onClick={()=>setPage('Projetos')}>Projetos</button>
  <button type="button" aria-pressed={page==='Relatórios'} onClick={()=>setPage('Relatórios')}>Relatórios</button>
 </div>}
 {jiraArea&&<div className="workspace-view-switch" role="group" aria-label="Visão do Jira">
  <button type="button" aria-pressed={page==='Integrações'} onClick={()=>setPage('Integrações')}>Conexão e importação</button>
  <button type="button" aria-pressed={page==='Sincronizações'} onClick={()=>setPage('Sincronizações')}>Envios e status</button>
 </div>}
 {hoursArea&&<div className="workspace-view-switch" role="group" aria-label="Visão de horas">
  <button type="button" aria-pressed={page==='Horas registradas'} onClick={()=>setPage('Horas registradas')}>Lançamentos</button>
  <button type="button" aria-pressed={page==='Revisão diária'} onClick={()=>setPage('Revisão diária')}>Fim do dia</button>
  <button type="button" disabled={busy} onClick={()=>void refresh()}>Atualizar horas</button>
 </div>}
 {page==='Quadro Kanban'&&<section className="panel kanban-panel">
  <div className="section-heading"><div className="title-with-icon"><Columns3 size={18}/><h3>Quadro Kanban</h3><span className="subtle">{tasks.length} tarefas</span></div><div className="kanban-header-actions">{selectProject}</div></div>
  <div className="kanban">{Object.entries(statuses).map(([k,v])=>{const column=tasks.filter(t=>t.status===k);if(!alphabeticalTasks)column.sort((a,b)=>cardRanks.get(a.id)!-cardRanks.get(b.id)!);return <div className={'column '+k+(k==='doing'&&wipExceeded?' over-limit':'')} key={k} onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();const t=board.tasks.find(t=>t.id===Number(e.dataTransfer.getData('text/plain')));if(!t||busy)return;if(t.status!==k){move(t,k);return}const target=(e.target as HTMLElement).closest<HTMLElement>("[data-kanban-task]");const targetId=Number(target?.dataset.kanbanTask);if(column.some(task=>task.id===targetId))reorderCard(t.id,targetId)}}><div className="column-heading"><span className="status-dot"/>{v}<span className={'count'+(k==='doing'&&wipExceeded?' over-limit':'')} title={k==='doing'&&wipLimit?`Limite de ${wipLimit} tarefas em andamento`:undefined}>{tasks.filter(t=>t.status===k).length}{k==='doing'&&wipLimit?`/${wipLimit}`:''}</span><button className="icon-button" aria-label={'Adicionar tarefa em '+v} onClick={()=>newTask(k)}><Plus size={14}/></button></div><ProgressiveTasks items={column} step={5} resetKey={JSON.stringify(currentFilter)+profileName} label={v}>{visible=><div className="cards">{visible.map(t=><KanbanTaskCard key={t.id} onLinkJira={jiraProjects.has(t.project_id)?()=>setLinkTask(t):undefined} spentHours={taskHours(t.id)} task={t} onUp={column.indexOf(t)>0?()=>reorderCard(t.id,column[column.indexOf(t)-1].id):undefined} onDown={column.indexOf(t)<column.length-1?()=>reorderCard(t.id,column[column.indexOf(t)+1].id):undefined} projectName={projectName(t.project_id)} labels={board.labels} checklist={checklistForTask(t.id)} commentCount={commentsForTask(t.id).length} pending={pendingDependencies(t)} timer={timerForTask(t.id)} busy={busy} onJiraChanged={refresh} onEdit={()=>setModal({kind:'task',task:t})} onHours={()=>setModal({kind:'hours',task:t})} onStart={()=>startTimer(t)} onPause={()=>pauseTimer(t.id)} onResume={()=>resumeTimer(t.id)} onStop={()=>stopTimer(t.id)}/>)}{!tasks.some(t=>t.status===k)&&<div className="column-empty">Arraste uma tarefa para cá</div>}</div>}</ProgressiveTasks><button className="add-task" onClick={()=>newTask(k)}><Plus size={14}/> Adicionar tarefa</button></div>})}</div>
 </section>}
 {page==='Tarefas'&&<section className="panel tasks-panel"><div className="section-heading"><div><h3>Todas as tarefas</h3><p className="subtle">Acompanhe o que precisa da sua atenção.</p></div>{selectProject}</div>{taskTable}</section>}
 {page==='Projetos'&&<ProjectsPage board={board} query={query} setProject={setProject} setPage={setPage} setModal={setModal} mutate={mutate} onJiraChanged={refresh}/>}
 {jiraImportOpen&&<ModalFrame labelledBy="jira-import-title" onClose={()=>setJiraImportOpen(false)}>
  <section className="modal task-modal">
   <div className="section-heading"><h2 id="jira-import-title">Importar do Jira</h2><button type="button" className="icon-button" aria-label="Fechar importação" onClick={()=>setJiraImportOpen(false)}><X size={20}/></button></div>
   {onDemand(<JiraSettings importOnly onChanged={refresh}/>)}
  </section>
 </ModalFrame>}
 {page==='Horas registradas'&&<HoursPage entries={board.entries} tasks={[...board.tasks,...board.archived_tasks]} projects={[...board.projects,...board.archived_projects]} onEdit={entry=>setModal({kind:'hours',entry})} onDelete={entry=>{if(confirm(deleteEntryQuestion(entry)))void mutate('/entries/'+entry.id,'DELETE')}}/>}
 {page==='Relatórios'&&onDemand(<ReportsPage entries={board.entries} tasks={board.tasks} projects={board.projects} from={reportFrom} to={reportTo} project={reportProject} onFrom={setReportFrom} onTo={setReportTo} onProject={setReportProject} onExportCsv={()=>void exportReport()} onExportPdf={()=>void exportPdfReport()}/>)}
 {page==='Revisão diária'&&onDemand(<DailyTimeReview entries={board.entries} onEdit={entry=>setModal({kind:'hours',entry})} onTask={id=>{const task=board.tasks.find(t=>t.id===id);if(task)setModal({kind:'task',task})}} onChanged={refresh}/>)}
 {page==='Sincronizações'&&onDemand(<SyncCenter onTask={id=>{const task=board.tasks.find(t=>t.id===id);if(task)setModal({kind:'task',task})}} onSettings={()=>setPage('Integrações')} onChanged={refresh}/>)}
 {page==='Integrações'&&<><JiraOverview result={jiraRefresh} linkedTasks={board.tasks.filter(task=>task.jira).length} pendingEntries={jiraPending} pendingHours={jiraPendingHours} onResult={setJiraRefresh} onChanged={refresh} onReview={()=>setPage('Revisão diária')}/>{onDemand(<JiraSettings onChanged={refresh}/>)}</>}
 {page==='Lixeira'&&onDemand(<TrashPage onChanged={refresh}/>)}
 {page==='Arquivados'&&<ArchivedPage board={board} busy={busy} projectName={projectName} mutate={mutate}/>} </>}<footer>Um passo de cada vez. Um projeto de cada vez.<span>{APP_NAME} © {new Date().getFullYear()}</span></footer></main></div>
 {modal&&<WorkspaceEditorModal key={`${modal.kind}-${modal.task?.id||modal.project?.id||modal.entry?.id||modal.label?.id||"new"}`} modal={modal} board={board} busy={busy} error={error} project={project} profileName={profileName} today={today} newTaskDate={newTaskDate} setModal={setModal} submit={submit} refresh={refresh} mutate={mutate} checklistForTask={checklistForTask} attachmentsForTask={attachmentsForTask} commentsForTask={commentsForTask} checklistDraft={checklistDraft} setChecklistDraft={setChecklistDraft} commentDraft={commentDraft} setCommentDraft={setCommentDraft} addChecklistItem={addChecklistItem} updateChecklistItem={updateChecklistItem} removeChecklistItem={removeChecklistItem} addAttachment={addAttachment} openAttachment={openAttachment} removeAttachment={removeAttachment} addComment={addComment} removeComment={removeComment}/>}
 {linkTask&&<ModalFrame labelledBy="link-jira-title" onClose={()=>setLinkTask(null)}><section className="modal task-modal"><div className="section-heading"><h2 id="link-jira-title">Vincular “{linkTask.title}” ao Jira</h2><button className="icon-button" aria-label="Fechar" data-close-modal onClick={()=>setLinkTask(null)}><X size={20}/></button></div><p className="subtle">Escolha o projeto, busque pelo nome ou pela chave e vincule. As horas desta tarefa passam a poder ser enviadas para a tarefa escolhida.</p>{onDemand(<JiraTaskSearch open busy={busy} onSelect={key=>void (async()=>{setBusy(true);setError('');try{await apiRequest(`/integrations/jira/tasks/${linkTask.id}/link`,'PUT',{issue_key:key});setLinkTask(null);await refresh()}catch(e){setError((e as Error).message)}finally{setBusy(false)}})()}/>)}{error&&<p className="error" role="alert">{error}</p>}</section></ModalFrame>}
 {paletteOpen&&<CommandPalette commands={paletteCommands()} onClose={()=>setPaletteOpen(false)}/>}
 {shortcutsOpen&&<ModalFrame labelledBy="shortcuts-title" onClose={()=>setShortcutsOpen(false)}><section className="modal"><div className="section-heading"><h2 id="shortcuts-title">Atalhos de teclado</h2><button className="icon-button" aria-label="Fechar" data-close-modal onClick={()=>setShortcutsOpen(false)}><X size={20}/></button></div><dl className="shortcut-list">{shortcutList.map(([key,text])=><Fragment key={key}><dt><kbd>{key}</kbd></dt><dd>{text}</dd></Fragment>)}</dl><p className="subtle">Os atalhos não funcionam enquanto você digita em um campo ou com uma janela aberta.</p></section></ModalFrame>}
 {notificationsOpen&&<ModalFrame labelledBy="notifications-title" onClose={()=>setNotificationsOpen(false)}><section className="modal deadline-modal" ><div className="section-heading"><div><h2 id="notifications-title">Avisos de prazo</h2><p className="subtle">Tarefas vencidas ou com prazo nos próximos três dias.</p></div><button className="icon-button" aria-label="Fechar" onClick={()=>setNotificationsOpen(false)}><X size={20}/></button></div>{deadlineAlerts.length?deadlineAlerts.map(alert=><button className={'deadline-row '+alert.kind} key={alert.task.id} onClick={()=>{setNotificationsOpen(false);setModal({kind:'task',task:alert.task})}}><span className="deadline-status"><AlertTriangle size={15}/></span><span><strong>{alert.task.title}</strong><small>{projectName(alert.task.project_id)} · {fmt(alert.task.due_date)}</small></span><b>{deadlineLabel(alert.days)}</b><ChevronRight size={15}/></button>):<div className="empty"><CircleCheck size={28}/><h3>Nenhum prazo próximo</h3><p>As tarefas concluídas e sem prazo não geram avisos.</p></div>}</section></ModalFrame>} <ProfileModal open={profileOpen} name={profileName} busy={profileBusy} error={profileError} onClose={()=>setProfileOpen(false)} onSubmit={saveProfile}/>
 {releaseDialog&&<ReleaseNotesDialog mode={releaseDialog.mode} version={releaseDialog.version} markdown={releaseDialog.markdown} busy={updateInfo.status==='installing'} canInstall={Boolean(updateInfo.download_ready)} onInstall={()=>void installUpdate()} onClose={closeReleaseDialog}/>}
 <SettingsModal open={settingsOpen} settings={settings} busy={settingsBusy} error={settingsError} update={updateInfo} onClose={()=>setSettingsOpen(false)} onSubmit={saveSettings} onBackup={()=>void exportBackup()} onRestore={()=>void importBackup()} onCheckUpdate={()=>void checkForUpdate()} onInstallUpdate={()=>void installUpdate()}/>
 </div>
}
