import { useState } from 'react';
import { describe,it,expect,vi,beforeEach } from 'vitest';
import { render,screen,within,waitFor,fireEvent,renderHook,act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { apiRequest } from '../../src/api';
import { InterfacePreferencesProvider } from '../../src/InterfacePreferences';
import App from '../../src/App';
import ModalFrame from '../../src/ModalFrame';
import PagedList from '../../src/PagedList';
import useTimerClock from '../../src/useTimerClock';
import { board as makeBoard } from './fixture';
import type { Board } from '../../src/types';
vi.mock('../../src/api',()=>({apiRequest:vi.fn()}));
let data:Board;
beforeEach(()=>{
 data=makeBoard();
 vi.mocked(apiRequest).mockImplementation(async(path,method='GET',body:any)=>{
  if(path==='/board')return structuredClone(data);
  if(path==='/profile')return {display_name:'Ana'};
  if(path==='/settings')return {board_name:'Teste',theme:'azul',appearance:'light',notifications_enabled:false};
  if(path==='/preferences')return {page:'Dashboard'};
  if(path.startsWith('/integrations/runrunit'))return {configured:false};
  if(path==='/integrations/jira')return {configured:false};
  if(path.startsWith('/integrations/jira/tasks'))return {link:null,pending:[],records:[]};
  if(path.startsWith('/tasks/')&&path.endsWith('/history'))return [];
  if(path==='/tasks/1'&&method==='PUT'){data.tasks[0]={...data.tasks[0],...body};return data.tasks[0];}
  if(path==='/entries'&&method==='POST'){const entry={id:1,task_title:'Entrega',created_at:body.work_date+'T12:00:00+00:00',...body};data.entries.push(entry);return entry;}
  if(path==='/timers')return structuredClone(data.active_timers);
  if(path==='/timer/start'){data.active_timers.push({task_id:body.task_id,started_at:new Date().toISOString(),elapsed_seconds:0,paused_at:null});return structuredClone(data.active_timers.at(-1));}
  const timer=path.match(/^\/timer\/(\d+)\/(pause|resume|stop)$/);
  if(timer){const id=Number(timer[1]),row=data.active_timers.find(t=>t.task_id===id)!;if(timer[2]==='pause')row.paused_at=new Date().toISOString();else if(timer[2]==='resume')row.paused_at=null;else{data.active_timers=data.active_timers.filter(t=>t.task_id!==id);data.entries.push({id:1,task_id:id,task_title:'Entrega',hours:1/60,note:'Cronômetro',created_at:new Date().toISOString()});}return structuredClone(row);}
  throw new Error(`Consulta não prevista no teste: ${method} ${path}`);
 });
});
async function workspace(){render(<InterfacePreferencesProvider><App/></InterfacePreferencesProvider>);await screen.findByRole('heading',{name:'Hoje'});return userEvent.setup();}
describe('Fluxos principais da interface',()=>{
 it('edita uma tarefa e mostra o valor salvo',async()=>{
  data.tasks[0]={...data.tasks[0],label_ids:[7],dependency_ids:[2],recurrence:'weekly',recurrence_end:'2026-12-31'};
  const user=await workspace();await user.click(within(screen.getByRole('navigation')).getByRole('button',{name:/^Tarefas/}));
  await user.click(screen.getByRole('button',{name:'Editar Entrega'}));
  expect(screen.queryByText('Checklist')).not.toBeInTheDocument();expect(screen.queryByText('Etiquetas')).not.toBeInTheDocument();
  const dialog=screen.getByRole('dialog',{name:'Editar tarefa'}),title=within(dialog).getByRole('textbox',{name:'Título'});
  expect(title).toHaveFocus();await user.clear(title);await user.type(title,'Entrega revisada');await user.click(within(dialog).getByRole('button',{name:'Salvar'}));
  await waitFor(()=>expect(screen.queryByRole('dialog')).not.toBeInTheDocument());expect(screen.getByRole('button',{name:'Entrega revisada'})).toBeInTheDocument();
  // Fields that left the form keep their saved values.
  expect(apiRequest).toHaveBeenCalledWith('/tasks/1','PUT',expect.objectContaining({title:'Entrega revisada',label_ids:[7],dependency_ids:[2],recurrence:'weekly',recurrence_end:'2026-12-31'}));
 });
 it('preserva o rascunho ao cancelar e permite descartar explicitamente',async()=>{
  const user=await workspace();await user.click(screen.getAllByRole('button',{name:'Editar Entrega'})[0]);
  await user.type(screen.getByRole('textbox',{name:'Título'}),' alterada');await user.click(screen.getByRole('button',{name:'Cancelar'}));
  expect(screen.getByRole('dialog',{name:'Descartar alterações?'})).toBeInTheDocument();await user.click(screen.getByRole('button',{name:'Continuar editando'}));
  expect(screen.getByRole('textbox',{name:'Título'})).toHaveValue('Entrega alterada');await user.click(screen.getByRole('button',{name:'Cancelar'}));await user.click(screen.getByRole('button',{name:'Descartar e fechar'}));
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument();expect(apiRequest).not.toHaveBeenCalledWith('/tasks/1','PUT',expect.anything());
 });
 it('registra horas em uma data anterior com minutos precisos',async()=>{
  const user=await workspace();await user.click(screen.getAllByRole('button',{name:'Registrar horas de Entrega'})[0]);
  const dialog=screen.getByRole('dialog',{name:'Registrar horas'});
  await user.clear(within(dialog).getByRole('spinbutton',{name:'Horas'}));await user.type(within(dialog).getByRole('spinbutton',{name:'Horas'}),'1');
  await user.clear(within(dialog).getByRole('spinbutton',{name:'Minutos'}));await user.type(within(dialog).getByRole('spinbutton',{name:'Minutos'}),'30');
  fireEvent.change(within(dialog).getByLabelText('Data do trabalho'),{target:{value:'2026-09-30'}});await user.click(within(dialog).getByRole('button',{name:'Salvar'}));
  await waitFor(()=>expect(apiRequest).toHaveBeenCalledWith('/entries','POST',expect.objectContaining({hours:1.5,work_date:'2026-09-30'})));
 });
 it('mantém cronômetros paralelos e permite pausar, retomar e parar somente um',async()=>{
  const user=await workspace();await user.click(within(screen.getByRole('navigation')).getByRole('button',{name:/^Tarefas/}));await user.click(screen.getByRole('button',{name:'Quadro Kanban',exact:true}));
  const card=(title:string)=>within(screen.getByRole('button',{name:title,exact:true}).closest('article')!);
  await user.click(card('Entrega').getByRole('button',{name:'Iniciar'}));await user.click(card('Revisão').getByRole('button',{name:'Iniciar'}));
  expect(card('Entrega').getByRole('button',{name:'Pausar'})).toBeInTheDocument();expect(card('Revisão').getByRole('button',{name:'Pausar'})).toBeInTheDocument();await user.click(card('Entrega').getByRole('button',{name:'Pausar'}));expect(card('Entrega').getByRole('button',{name:'Retomar'})).toBeInTheDocument();
  const desk=within(screen.getByRole('region',{name:'Cronômetros'}));
  await user.click(desk.getByRole('button',{name:'Ver 2 cronômetros'}));
  expect(desk.getByText('Revisão')).toBeInTheDocument();
  await user.click(desk.getByRole('button',{name:'Retomar'}));
  expect(vi.mocked(apiRequest).mock.calls.filter(([path])=>path==='/board')).toHaveLength(1);
  await user.click(desk.getAllByRole('button',{name:'Parar e registrar'})[0]);
  expect(card('Entrega').getByRole('button',{name:'Iniciar'})).toBeInTheDocument();expect(card('Revisão').getByRole('button',{name:'Pausar'})).toBeInTheDocument();
 });
 it.each([
  ['sent',/já foi enviado ao Jira[\s\S]*continuam no Jira/],
  ['uncertain',/ainda não foi confirmado[\s\S]*confira no Jira/],
  ['failed',/^Excluir este registro de horas\?$/],
  ['pending',/^Excluir este registro de horas\?$/],
 ])('ao excluir horas, avisa quando elas estão ou podem estar no Jira (%s)',async(state,message)=>{
  data.entries=[{id:9,task_id:1,task_title:'Entrega',hours:1,note:'',created_at:'2026-10-01T12:00:00+00:00',jira_state:state}];
  const ask=vi.spyOn(window,'confirm').mockReturnValue(false);const user=await workspace();
  await user.click(within(screen.getByRole('navigation')).getByRole('button',{name:'Horas'}));await user.click(screen.getByRole('button',{name:'Excluir registro de Entrega'}));
  expect(ask).toHaveBeenCalledTimes(1);expect(ask.mock.calls[0][0]).toMatch(message);
  expect(apiRequest).not.toHaveBeenCalledWith('/entries/9','DELETE');ask.mockRestore();
 });
 it('filtra tarefas pela busca sem modificar o quadro',async()=>{
  const user=await workspace();await user.click(within(screen.getByRole('navigation')).getByRole('button',{name:/^Tarefas/}));await user.type(screen.getByRole('textbox',{name:'Buscar projetos e tarefas'}),'Revisão');
  expect(screen.getByRole('button',{name:'Revisão',exact:true})).toBeInTheDocument();expect(screen.queryByRole('button',{name:'Entrega',exact:true})).not.toBeInTheDocument();expect(data.tasks).toHaveLength(2);
 });
});
describe('Listas, teclado e contagem do cronômetro',()=>{
 it('pagina uma lista grande e reinicia a página quando a busca muda',async()=>{
  const user=userEvent.setup();render(<PagedList items={Array.from({length:45},(_,id)=>({id,title:`Tarefa ${id+1}`}))} searchText={row=>row.title} render={row=><p key={row.id}>{row.title}</p>}/>);
  expect(screen.getByText('1–20 de 45')).toBeInTheDocument();await user.click(screen.getByRole('button',{name:'Próxima'}));expect(screen.getByText('21–40 de 45')).toBeInTheDocument();await user.type(screen.getByRole('textbox',{name:'Buscar nesta lista'}),'Tarefa 45');expect(screen.getByText('1–1 de 1')).toBeInTheDocument();
 });
 it('mantém Tab no diálogo e devolve foco ao controle que abriu',async()=>{
  const user=userEvent.setup();function Harness(){const [open,setOpen]=useState(false);return <><button onClick={()=>setOpen(true)}>Abrir</button>{open&&<ModalFrame labelledBy="dialog-title" onClose={()=>setOpen(false)}><h2 id="dialog-title">Editor de teste</h2><input aria-label="Nome"/><button onClick={()=>setOpen(false)}>Fechar</button></ModalFrame>}</>;}
  render(<Harness/>);await user.click(screen.getByRole('button',{name:'Abrir'}));expect(screen.getByRole('textbox',{name:'Nome'})).toHaveFocus();
  await user.tab({shift:true});expect(screen.getByRole('button',{name:'Fechar'})).toHaveFocus();await user.tab();expect(screen.getByRole('textbox',{name:'Nome'})).toHaveFocus();await user.click(screen.getByRole('button',{name:'Fechar'}));expect(screen.getByRole('button',{name:'Abrir'})).toHaveFocus();
 });
 it('atualiza o tempo em execução e mantém o tempo pausado',()=>{
  vi.useFakeTimers();vi.setSystemTime(new Date('2026-10-07T12:00:00Z'));
  const running={task_id:1,started_at:'2026-10-07T11:59:50Z',elapsed_seconds:5,paused_at:null};const paused={...running,task_id:2,elapsed_seconds:30,paused_at:'2026-10-07T11:59:55Z'};
  const {result,unmount}=renderHook(()=>useTimerClock([running,paused]));expect(result.current(running)).toBe(15);act(()=>vi.advanceTimersByTime(3000));expect(result.current(running)).toBe(18);expect(result.current(paused)).toBe(30);unmount();expect(vi.getTimerCount()).toBe(0);
 });
});
