import { beforeEach,expect,it,vi } from 'vitest';
import { render,screen,waitFor,within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { apiRequest } from '../../src/api';
import TaskTable from '../../src/TaskTable';
import type { Task } from '../../src/types';
import { task } from './fixture';
vi.mock('../../src/api',()=>({apiRequest:vi.fn()}));

const status={id:'13',name:'Em Implantação',category:'indeterminate',column:'doing'};
const linked=():Task=>({...task(7,'Vinculada'),status:'doing',jira:{issue_key:'ION-7',jira_status:status} as Task['jira']});
const table=(tasks:Task[],onJiraChanged?:()=>void)=><TaskTable tasks={tasks} projectName={()=>'Cliente'} taskHours={()=>0} onEdit={vi.fn()} onJiraChanged={onJiraChanged}/>;
const row=(title:string)=>screen.getByRole('button',{name:'Editar '+title}).closest('tr')!;
beforeEach(()=>{vi.mocked(apiRequest).mockReset()});

it('mostra o Status Jira só nas tarefas vinculadas',()=>{
 render(table([linked(),task(1,'Local')],vi.fn()));
 expect(within(row('Vinculada')).getByRole('button',{name:'Status do Jira de ION-7: Em Implantação. Alterar'})).toBeInTheDocument();
 expect(within(row('Local')).queryByRole('button',{name:/Status do Jira/})).not.toBeInTheDocument();
});

it('avisa quando o status do Jira não corresponde à coluna da tarefa',()=>{
 render(table([{...linked(),status:'todo'}],vi.fn()));
 expect(screen.getByRole('button',{name:'Escolher status do Jira para ION-7'})).toBeInTheDocument();
});

it('não mostra o Status Jira onde ele não pode ser alterado',()=>{
 render(table([linked()]));
 expect(screen.queryByRole('button',{name:/Status do Jira/})).not.toBeInTheDocument();
});

it('envia ao Jira o status escolhido na lista e atualiza o quadro',async()=>{
 const other={...status,id:'15',name:'Em Homologação'};
 vi.mocked(apiRequest).mockImplementation(async(_path,method)=>method==='PUT'?{jira_status:other}:{current:status,column:'doing',options:[status,other],fallback:false,remembered:''});
 const onJiraChanged=vi.fn(),user=userEvent.setup();
 render(table([linked()],onJiraChanged));
 await user.click(screen.getByRole('button',{name:/Status do Jira de ION-7/}));
 await user.selectOptions(await screen.findByRole('combobox',{name:'Status do Jira para ION-7'}),'15');
 await waitFor(()=>expect(onJiraChanged).toHaveBeenCalledOnce());
 expect(apiRequest).toHaveBeenCalledWith('/integrations/jira/tasks/7/jira-statuses?column=doing');
 expect(apiRequest).toHaveBeenCalledWith('/integrations/jira/tasks/7/jira-status','PUT',{status_id:'15',column:undefined});
});
