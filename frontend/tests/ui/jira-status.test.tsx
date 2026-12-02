import { beforeEach,it,expect,vi } from 'vitest';
import { render,screen,waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { apiRequest } from '../../src/api';
import { JiraStatusChip,JiraStatusSelect,needsJiraChoice } from '../../src/JiraStatusField';
vi.mock('../../src/api',()=>({apiRequest:vi.fn()}));

const current={id:'13',name:'Em Implantação',category:'indeterminate',column:'doing'};
const options={current,column:'todo',fallback:false,remembered:'',options:[
 {id:'10',name:'Pronto para Implantação',category:'new',column:'todo'},
 {id:'11',name:'Aguardando Requisitos',category:'new',column:'todo'},
]};
beforeEach(()=>{vi.mocked(apiRequest).mockReset()});

it('pede a escolha quando o status do Jira não corresponde à coluna',()=>{
 expect(needsJiraChoice(current,'todo')).toBe(true);
 expect(needsJiraChoice(current,'doing')).toBe(false);
 expect(needsJiraChoice(null,'todo')).toBe(false);
});

it('no cartão, mostra só os status da coluna e envia a escolha',async()=>{
 vi.mocked(apiRequest).mockImplementation(async(path,method)=>{
  if(path==='/integrations/jira/tasks/7/jira-statuses?column=todo')return options;
  if(path==='/integrations/jira/tasks/7/jira-status'&&method==='PUT')return {jira_status:{...options.options[1],column:'todo'}};
  throw new Error(path);
 });
 const onChanged=vi.fn().mockResolvedValue(undefined);
 const user=userEvent.setup();
 render(<JiraStatusChip kind="task" id={7} column="todo" issueKey="ION-7" status={current} onChanged={onChanged}/>);
 await user.click(screen.getByRole('button',{name:'Escolher status do Jira para ION-7'}));
 const select=await screen.findByRole('combobox',{name:'Status do Jira para ION-7'});
 expect([...(select as HTMLSelectElement).options].map(o=>o.text)).toEqual(['Escolher…','Pronto para Implantação','Aguardando Requisitos']);
 await user.selectOptions(select,'11');
 await waitFor(()=>expect(apiRequest).toHaveBeenCalledWith('/integrations/jira/tasks/7/jira-status','PUT',{status_id:'11',column:undefined}));
 expect(onChanged).toHaveBeenCalled();
});

it('no projeto, usa o épico e mostra o status atual quando ele já corresponde',async()=>{
 vi.mocked(apiRequest).mockResolvedValue({...options,column:'active',current:{...current,column:'active'},options:[{...current,column:'active'}]});
 const user=userEvent.setup();
 render(<JiraStatusChip kind="project" id={3} column="active" issueKey="ION-1" status={{...current,column:'active'}} onChanged={vi.fn()}/>);
 await user.click(screen.getByRole('button',{name:'Status do Jira de ION-1: Em Implantação. Alterar'}));
 expect(await screen.findByRole('combobox',{name:'Status do Jira para ION-1'})).toHaveDisplayValue('Em Implantação (atual)');
 expect(apiRequest).toHaveBeenCalledWith('/integrations/jira/local-projects/3/jira-statuses?column=active');
});

it('no formulário, as opções seguem o status escolhido e o automático usa a escolha lembrada',async()=>{
 vi.mocked(apiRequest).mockImplementation(async path=>path.endsWith('column=todo')?{...options,remembered:'11'}:{...options,column:'done',options:[{id:'14',name:'Done',category:'done',column:'done'}]});
 const {rerender}=render(<form><JiraStatusSelect kind="task" id={7} column="todo" status={current}/></form>);
 // The field is rebuilt when the options arrive, so it is looked up again each time.
 await waitFor(()=>expect(screen.getByRole('combobox',{name:/Status Jira/})).toHaveDisplayValue('Automático: Aguardando Requisitos'));
 rerender(<form><JiraStatusSelect kind="task" id={7} column="done" status={current}/></form>);
 await waitFor(()=>expect(screen.getByRole('combobox',{name:/Status Jira/})).toHaveDisplayValue('Automático: Done'));
 expect(screen.getByRole('combobox',{name:/Status Jira/})).toHaveAttribute('name','jira_status_id');
});
