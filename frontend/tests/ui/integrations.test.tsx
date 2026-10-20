import { describe,it,expect,vi } from 'vitest';
import { render,screen,within,waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { apiRequest } from '../../src/api';
import JiraTaskSearch from '../../src/JiraTaskSearch';
import { JiraTaskLink } from '../../src/JiraIntegration';
import RunrunTaskLink from '../../src/RunrunTaskLink';
import { task } from './fixture';
vi.mock('../../src/api',()=>({apiRequest:vi.fn()}));
describe('Busca e segurança dos envios na interface',()=>{
 it('busca uma tarefa Jira por texto e só vincula após escolher o destino',async()=>{
  vi.mocked(apiRequest).mockImplementation(async path=>path.endsWith('/projects')||path.includes('/projects?')?[{key:'ION',name:'Implantação'}]:[{key:'ION-123',fields:{summary:'Oferta SKU',status:{name:'A fazer'}}}]);
  const select=vi.fn(),user=userEvent.setup();render(<JiraTaskSearch busy={false} onSelect={select}/>);
  await user.click(screen.getByText('Buscar uma tarefa no Jira'));await waitFor(()=>expect(screen.getByRole('option',{name:'ION · Implantação'})).toBeInTheDocument());await user.selectOptions(screen.getByRole('combobox',{name:'Projeto Jira'}),'ION');await user.type(screen.getByRole('textbox',{name:'Nome ou chave da tarefa'}),'oferta SKU');await user.click(screen.getByRole('button',{name:'Buscar tarefas'}));
  await screen.findByText('ION-123 · Oferta SKU');expect(apiRequest).toHaveBeenCalledWith('/integrations/jira/projects/ION/issues?q=oferta%20SKU');expect(select).not.toHaveBeenCalled();await user.click(screen.getByRole('button',{name:'Vincular a esta tarefa'}));expect(select).toHaveBeenCalledWith('ION-123');
 });
 it('mostra falhas de consulta sem apresentar resultados de uma busca anterior',async()=>{
  vi.mocked(apiRequest).mockImplementation(async path=>{if(path.includes('/projects?'))return [{key:'ION',name:'Teste'}];throw new Error('Sem acesso ao projeto Jira.');});
  const user=userEvent.setup();render(<JiraTaskSearch busy={false} onSelect={vi.fn()}/>);await user.click(screen.getByText('Buscar uma tarefa no Jira'));await screen.findByRole('option',{name:'ION · Teste'});await user.selectOptions(screen.getByRole('combobox',{name:'Projeto Jira'}),'ION');await user.click(screen.getByRole('button',{name:'Buscar tarefas'}));expect(await screen.findByRole('alert')).toHaveTextContent('Sem acesso ao projeto Jira.');expect(screen.queryByRole('button',{name:'Vincular a esta tarefa'})).not.toBeInTheDocument();
 });
 it('não oferece novo envio para um registro Jira com resultado incerto',async()=>{
  vi.mocked(apiRequest).mockImplementation(async path=>path.includes('/projects?')?[]:path==='/integrations/jira'?{configured:true}:{link:{site:'https://ionsistemas.atlassian.net',issue_key:'ION-123',summary:'Oferta',origin:'linked'},pending:[],records:[{entry_id:7,state:'uncertain',issue_key:'ION-123',worklog_id:'',error:'Sem confirmação'}]});
  const user=userEvent.setup();render(<JiraTaskLink taskId={1} onChanged={vi.fn()}/>);await screen.findByText(/ION-123 · Oferta/);await user.click(screen.getByText('Jira'));await user.click(screen.getByText('Histórico de envios (1)'));expect(screen.getByText(/O resultado não foi confirmado/)).toBeInTheDocument();expect(screen.getByRole('button',{name:'Enviar todas as horas pendentes (0)'})).toBeDisabled();expect(screen.queryByRole('button',{name:'Enviar este registro'})).not.toBeInTheDocument();
 });
 it('filtra a lista de tarefas Runrun.it mantendo o vínculo escolhido',async()=>{
  vi.mocked(apiRequest).mockImplementation(async(path,method)=>{
   if(path==='/integrations/runrunit')return {configured:true};
   if(path==='/integrations/runrunit/boards')return [{id:1,name:'Implantação'}];
   if(path==='/integrations/runrunit/preview')return {tasks:[{id:10,title:'Oferta SKU',project_name:'Cliente A',linked_count:0},{id:11,title:'Relatório',project_name:'Cliente B',linked_count:2}]};
   if(path==='/integrations/runrunit/link'&&method==='POST')return {ok:true};
   throw new Error(path);
  });
  const user=userEvent.setup(),changed=vi.fn();render(<RunrunTaskLink task={task()} entries={[]} onChanged={changed}/>);
  await user.click(screen.getByText('Runrun.it'));await screen.findByRole('option',{name:'Implantação'});
  await user.selectOptions(screen.getByRole('combobox',{name:'Quadro'}),'1');await user.click(screen.getByRole('button',{name:'Carregar tarefas'}));
  const search=await screen.findByRole('textbox',{name:/Buscar tarefa/});await user.type(search,'Relatório');
  expect(screen.queryByRole('option',{name:/Oferta SKU/})).not.toBeInTheDocument();await user.selectOptions(screen.getByRole('combobox',{name:'Tarefa do Runrun.it'}),'11');await user.click(screen.getByRole('button',{name:'Confirmar vínculo'}));
  await waitFor(()=>expect(apiRequest).toHaveBeenCalledWith('/integrations/runrunit/link','POST',expect.objectContaining({runrunit_task_id:11,task_id:1})));
 });
});
