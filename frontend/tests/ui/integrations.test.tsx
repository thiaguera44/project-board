import { beforeEach,describe,it,expect,vi } from 'vitest';
import { render,screen,waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { apiRequest } from '../../src/api';
import JiraTaskSearch from '../../src/JiraTaskSearch';
import JiraImportPanel from '../../src/JiraImportPanel';
import { resetJiraProjectCache } from '../../src/JiraProjectPicker';
import { JiraTaskLink } from '../../src/JiraIntegration';
vi.mock('../../src/api',()=>({apiRequest:vi.fn()}));
describe('Busca e segurança dos envios na interface',()=>{
 beforeEach(()=>{resetJiraProjectCache();vi.mocked(apiRequest).mockReset()});
 it('envia a opção de agrupar a importação Jira por épicos',async()=>{
  vi.mocked(apiRequest).mockImplementation(async(path,method,body)=>{
   if(path.includes('/projects?')||path.endsWith('/projects'))return [{key:'ION',name:'Implantação'}];
   if(path.includes('/preview'))return [{key:'ION-100',values:{title:'Cliente A'},local:null,kind:'new',changes:[],conflicts:[],unavailable:false,remote_status:'A fazer',linked_count:0,issue_type:'Épico',is_epic:true}];
   if(path.endsWith('/import')&&method==='POST')return {created:0,updated:0,projects_created:1,tasks_moved:0,backup_created:true,skipped:[],body};
   throw new Error(path);
  });
  const user=userEvent.setup();render(<JiraImportPanel onChanged={vi.fn().mockResolvedValue(undefined)}/>);
  await screen.findByRole('option',{name:'ION · Implantação'});await user.selectOptions(screen.getByRole('combobox',{name:'Projeto Jira'}),'ION');
  await user.click(screen.getByRole('radio',{name:/Tarefas filtradas/}));expect(screen.getByRole('checkbox',{name:/Criar um projeto local para cada épico/})).toBeChecked();await user.click(screen.getByRole('button',{name:'Preparar prévia'}));
  expect(await screen.findByText('Este épico será usado como projeto local.')).toBeInTheDocument();expect(screen.getByRole('button',{name:'Importar seleção'})).toBeDisabled();await user.click(screen.getByRole('checkbox',{name:'Importar ION-100 · Cliente A'}));await user.click(screen.getByRole('button',{name:'Importar seleção'}));
  await waitFor(()=>expect(apiRequest).toHaveBeenCalledWith('/integrations/jira/projects/ION/import','POST',expect.objectContaining({group_by_epic:true,keys:['ION-100']})));
 });
 it('começa sem nada marcado e "Marcar" pega só o que está no filtro',async()=>{
  const row=(key:string,title:string)=>({key,values:{title},local:null,kind:'new',changes:[],conflicts:[],unavailable:false,remote_status:'A fazer',linked_count:0,issue_type:'Tarefa',is_epic:false});
  vi.mocked(apiRequest).mockImplementation(async(path,method)=>{
   if(path.includes('/projects?')||path.endsWith('/projects'))return [{key:'ION',name:'Implantação'}];
   if(path.includes('/preview'))return [row('ION-1','Grifos treinamento'),row('ION-2','Grifos homologação'),row('ION-3','Spani instalação')];
   if(path.endsWith('/import')&&method==='POST')return {created:2,updated:0,projects_created:0,tasks_moved:0,backup_created:true,skipped:[]};
   throw new Error(path);
  });
  const user=userEvent.setup();render(<JiraImportPanel onChanged={vi.fn().mockResolvedValue(undefined)}/>);
  await screen.findByRole('option',{name:'ION · Implantação'});await user.selectOptions(screen.getByRole('combobox',{name:'Projeto Jira'}),'ION');
  await user.click(screen.getByRole('radio',{name:/Tarefas filtradas/}));await user.click(screen.getByRole('button',{name:'Preparar prévia'}));
  for(const name of [/ION-1 ·/,/ION-2 ·/,/ION-3 ·/])expect(await screen.findByRole('checkbox',{name})).not.toBeChecked();
  expect(screen.getByText(/Nada marcado ainda/)).toBeInTheDocument();
  await user.type(screen.getByRole('textbox',{name:'Buscar nesta lista'}),'grifos');
  await user.click(screen.getByRole('button',{name:'Marcar as filtradas (2)'}));
  await user.clear(screen.getByRole('textbox',{name:'Buscar nesta lista'}));
  expect(screen.getByRole('checkbox',{name:/ION-1 ·/})).toBeChecked();expect(screen.getByRole('checkbox',{name:/ION-2 ·/})).toBeChecked();expect(screen.getByRole('checkbox',{name:/ION-3 ·/})).not.toBeChecked();
  expect(screen.getByRole('button',{name:'Marcar todas (3)'})).toBeInTheDocument();
  await user.click(screen.getByRole('button',{name:'Importar seleção'}));
  await waitFor(()=>expect(apiRequest).toHaveBeenCalledWith('/integrations/jira/projects/ION/import','POST',expect.objectContaining({keys:['ION-1','ION-2']})));
 });
 it('"Marcar os filtrados" nos épicos respeita a busca digitada',async()=>{
  vi.mocked(apiRequest).mockImplementation(async path=>{
   if(path.includes('/projects?')||path.endsWith('/projects'))return [{key:'IION',name:'Implantação'}];
   if(path.includes('/epics?'))return [{key:'IION-1',summary:'Grifos',status:'',done:false,assignee:'Thiago',imported:false},{key:'IION-2',summary:'Spani',status:'',done:false,assignee:'Thiago',imported:false},{key:'IION-3',summary:'Grifos Sul',status:'',done:false,assignee:'Thiago',imported:false}];
   if(path.includes('/preview'))return [];
   throw new Error(path);
  });
  const user=userEvent.setup();render(<JiraImportPanel onChanged={vi.fn().mockResolvedValue(undefined)}/>);
  await screen.findByRole('option',{name:'IION · Implantação'});await user.selectOptions(screen.getByRole('combobox',{name:'Projeto Jira'}),'IION');
  await user.click(screen.getByRole('button',{name:'Listar épicos'}));expect(await screen.findByRole('checkbox',{name:/IION-2 · Spani/})).not.toBeChecked();
  await user.type(screen.getByRole('searchbox',{name:'Buscar épico'}),'grifos');
  expect(screen.queryByRole('checkbox',{name:/IION-2 · Spani/})).not.toBeInTheDocument();
  await user.click(screen.getByRole('button',{name:'Marcar os filtrados (2)'}));
  await user.click(screen.getByRole('button',{name:'Preparar prévia'}));
  await waitFor(()=>expect(apiRequest).toHaveBeenCalledWith(expect.stringMatching(/epic_keys=IION-1%2CIION-3(&|$)/)));
 });
 it('libera um vínculo indisponível e atualiza a prévia',async()=>{
  let released=false;
  vi.mocked(apiRequest).mockImplementation(async(path,method)=>{
   if(path.includes('/projects?')||path.endsWith('/projects'))return [{key:'IION',name:'Implantação'}];
   if(path.includes('/unavailable-links/IION-5553')&&method==='DELETE'){released=true;return {removed:1,issue_key:'IION-5553'}}
   if(path.includes('/preview'))return [{key:'IION-5553',values:{title:'Grifos Distribuidora'},local:null,kind:'new',changes:[],conflicts:[],unavailable:!released,remote_status:'Pronto para implantação',linked_count:released?0:1,issue_type:'Epic',is_epic:true}];
   throw new Error(path);
  });
  const user=userEvent.setup();render(<JiraImportPanel onChanged={vi.fn().mockResolvedValue(undefined)}/>);
  await screen.findByRole('option',{name:'IION · Implantação'});await user.selectOptions(screen.getByRole('combobox',{name:'Projeto Jira'}),'IION');await user.click(screen.getByRole('radio',{name:/Tarefas filtradas/}));await user.click(screen.getByRole('button',{name:'Preparar prévia'}));
  await user.click(await screen.findByRole('button',{name:'Liberar somente este'}));
  expect(await screen.findByText(/já pode ser importado novamente/)).toBeInTheDocument();expect(screen.getByRole('checkbox',{name:/IION-5553/})).toBeEnabled();
 });
 it('libera vários vínculos indisponíveis de uma vez',async()=>{
  let released=false;vi.spyOn(window,'confirm').mockReturnValue(true);
  vi.mocked(apiRequest).mockImplementation(async(path,method,body)=>{
   if(path.includes('/projects?'))return [{key:'IION',name:'Implantação'}];
   if(path.endsWith('/unavailable-links/release')&&method==='POST'){expect(body).toEqual({keys:['IION-5553','IION-5554']});released=true;return {removed:2,released_keys:['IION-5553','IION-5554'],skipped_keys:[]}}
   if(path.includes('/preview'))return ['IION-5553','IION-5554'].map((key,index)=>({key,values:{title:`Grifos ${index+1}`},local:null,kind:'new',changes:[],conflicts:[],unavailable:!released,remote_status:'Pronto',linked_count:released?0:1}));
   throw new Error(path);
  });
  const user=userEvent.setup();render(<JiraImportPanel onChanged={vi.fn().mockResolvedValue(undefined)}/>);await screen.findByRole('option',{name:'IION · Implantação'});await user.selectOptions(screen.getByRole('combobox',{name:'Projeto Jira'}),'IION');await user.click(screen.getByRole('radio',{name:/Tarefas filtradas/}));await user.click(screen.getByRole('button',{name:'Preparar prévia'}));
  await user.click(await screen.findByRole('button',{name:'Selecionar bloqueados'}));await user.click(screen.getByRole('button',{name:'Liberar selecionados (2)'}));
  expect(await screen.findByText(/2 item\(ns\) liberado/)).toBeInTheDocument();expect(apiRequest).toHaveBeenCalledWith('/integrations/jira/projects/IION/unavailable-links/release','POST',{keys:['IION-5553','IION-5554']});
 });
 it('lista os épicos do responsável e prepara a prévia só dos marcados',async()=>{
  vi.mocked(apiRequest).mockImplementation(async path=>{
   if(path.includes('/projects?')||path.endsWith('/projects'))return [{key:'IION',name:'Implantação',lead:{displayName:'Carla Lima'}}];
   if(path.includes('/epics?'))return [{key:'IION-5553',summary:'Grifos',status:'Em andamento',done:false,assignee:'Thiago',imported:false},{key:'IION-5600',summary:'Spani',status:'A fazer',done:false,assignee:'Thiago',imported:true}];
   if(path.includes('/preview'))return [{key:'IION-5553',values:{title:'Grifos'},local:null,kind:'new',changes:[],conflicts:[],unavailable:false,remote_status:'Pronto',linked_count:0,issue_type:'Epic',is_epic:true}];
   throw new Error(path);
  });
  const user=userEvent.setup();render(<JiraImportPanel onChanged={vi.fn().mockResolvedValue(undefined)}/>);
  await screen.findByRole('option',{name:'IION · Implantação — Carla Lima'});
  await user.type(screen.getByRole('textbox',{name:'Responsável do projeto'}),'carla');expect(screen.getByRole('option',{name:'IION · Implantação — Carla Lima'})).toBeInTheDocument();
  await user.selectOptions(screen.getByRole('combobox',{name:'Projeto Jira'}),'IION');
  expect(screen.getByRole('button',{name:'Preparar prévia'})).toBeDisabled();
  await user.click(screen.getByRole('button',{name:'Listar épicos'}));
  await waitFor(()=>expect(apiRequest).toHaveBeenCalledWith(expect.stringMatching(/\/projects\/IION\/epics\?.*assignee=me/)));
  expect(await screen.findByText(/Em andamento · Thiago/)).toBeInTheDocument();expect(screen.getByText(/já importado/)).toBeInTheDocument();
  await user.click(screen.getByRole('checkbox',{name:/IION-5553 · Grifos/}));await user.click(screen.getByRole('button',{name:'Preparar prévia'}));
  await waitFor(()=>expect(apiRequest).toHaveBeenCalledWith(expect.stringMatching(/preview\?.*limit=0.*epic_keys=IION-5553/)));
  expect(vi.mocked(apiRequest).mock.calls.some(([path])=>String(path).includes('/preview')&&String(path).includes('assignee'))).toBe(false);
  expect(screen.getByRole('checkbox',{name:/Criar um projeto local para cada épico/})).toBeChecked();
 });
 it('filtra tarefas por responsável buscado, tipo e período no próprio Jira',async()=>{
  vi.mocked(apiRequest).mockImplementation(async path=>{
   if(path.includes('/projects?')||path.endsWith('/projects'))return [{key:'IION',name:'Implantação'}];
   if(path.includes('/issue-types'))return [{id:'10000',name:'Epic',hierarchy_level:1,subtask:false},{id:'10001',name:'Tarefa',hierarchy_level:0,subtask:false}];
   if(path.includes('/users?'))return [{account_id:'acc-ana',name:'Ana Souza'}];
   if(path.includes('/preview'))return [];
   throw new Error(path);
  });
  const user=userEvent.setup();render(<JiraImportPanel onChanged={vi.fn().mockResolvedValue(undefined)}/>);await screen.findByRole('option',{name:'IION · Implantação'});await user.selectOptions(screen.getByRole('combobox',{name:'Projeto Jira'}),'IION');
  await user.click(screen.getByRole('radio',{name:/Tarefas filtradas/}));
  await user.type(screen.getByRole('searchbox',{name:'Buscar pessoa'}),'ana');await user.click(await screen.findByRole('button',{name:'Ana Souza'}));
  expect(screen.getByRole('combobox',{name:'Responsável'})).toHaveValue('acc-ana');
  await user.selectOptions(await screen.findByRole('combobox',{name:'Tipo no Jira'}),'10001');expect(screen.queryByRole('option',{name:'Epic'})).not.toBeInTheDocument();
  await user.selectOptions(screen.getByRole('combobox',{name:'Atualizadas'}),'30');await user.click(screen.getByRole('button',{name:'Preparar prévia'}));
  await waitFor(()=>expect(apiRequest).toHaveBeenCalledWith(expect.stringMatching(/preview\?.*limit=301.*assignee=acc-ana.*types=10001.*updated_days=30/)));
 });
 it('busca uma tarefa Jira por texto e só vincula após escolher o destino',async()=>{
  vi.mocked(apiRequest).mockImplementation(async path=>path.endsWith('/projects')||path.includes('/projects?')?[{key:'ION',name:'Implantação'}]:[{key:'ION-123',fields:{summary:'Oferta SKU',status:{name:'A fazer'},issuetype:{name:'Tarefa'},parent:{key:'ION-100',fields:{summary:'Cliente | ION Vendas'}}}}]);
  const select=vi.fn(),user=userEvent.setup();render(<JiraTaskSearch busy={false} onSelect={select}/>);
  await user.click(screen.getByText('Buscar uma tarefa no Jira'));await waitFor(()=>expect(screen.getByRole('option',{name:'ION · Implantação'})).toBeInTheDocument());await user.selectOptions(screen.getByRole('combobox',{name:'Projeto Jira'}),'ION');await user.type(screen.getByRole('textbox',{name:'Nome ou chave da tarefa'}),'oferta SKU');await user.click(screen.getByRole('button',{name:'Buscar tarefas'}));
  await screen.findByText('ION-123 · Oferta SKU');expect(screen.getByText('Tarefa · A fazer')).toBeInTheDocument();expect(screen.getByText(/Pai Jira:/)).toHaveTextContent('ION-100 · Cliente | ION Vendas');expect(apiRequest).toHaveBeenCalledWith('/integrations/jira/projects/ION/issues?q=oferta%20SKU');expect(select).not.toHaveBeenCalled();await user.click(screen.getByRole('button',{name:'Vincular a esta tarefa'}));expect(select).toHaveBeenCalledWith('ION-123');
 });
 it('mostra falhas de consulta sem apresentar resultados de uma busca anterior',async()=>{
  vi.mocked(apiRequest).mockImplementation(async path=>{if(path.includes('/projects?'))return [{key:'ION',name:'Teste'}];throw new Error('Sem acesso ao projeto Jira.');});
  const user=userEvent.setup();render(<JiraTaskSearch busy={false} onSelect={vi.fn()}/>);await user.click(screen.getByText('Buscar uma tarefa no Jira'));await screen.findByRole('option',{name:'ION · Teste'});await user.selectOptions(screen.getByRole('combobox',{name:'Projeto Jira'}),'ION');await user.click(screen.getByRole('button',{name:'Buscar tarefas'}));expect(await screen.findByRole('alert')).toHaveTextContent('Sem acesso ao projeto Jira.');expect(screen.queryByRole('button',{name:'Vincular a esta tarefa'})).not.toBeInTheDocument();
 });
 it('não oferece novo envio para um registro Jira com resultado incerto',async()=>{
  vi.mocked(apiRequest).mockImplementation(async path=>path.includes('/projects?')?[]:path==='/integrations/jira'?{configured:true}:{link:{site:'https://ionsistemas.atlassian.net',issue_key:'ION-123',summary:'Oferta',origin:'linked'},pending:[],records:[{entry_id:7,state:'uncertain',issue_key:'ION-123',worklog_id:'',error:'Sem confirmação'}]});
  const user=userEvent.setup();render(<JiraTaskLink taskId={1} onChanged={vi.fn()}/>);await screen.findByText(/ION-123 · Oferta/);await user.click(screen.getByText('Jira'));await user.click(screen.getByText('Histórico de envios (1)'));expect(screen.getByText(/O resultado não foi confirmado/)).toBeInTheDocument();expect(screen.getByRole('button',{name:'Enviar todas as horas pendentes (0)'})).toBeDisabled();expect(screen.queryByRole('button',{name:'Enviar este registro'})).not.toBeInTheDocument();
 });
});
