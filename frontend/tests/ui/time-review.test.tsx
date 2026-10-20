import { it,expect,vi } from 'vitest';
import { render,screen,waitFor,fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import DailyTimeReview from '../../src/DailyTimeReview';
import { apiRequest } from '../../src/api';
vi.mock('../../src/api',()=>({apiRequest:vi.fn()}));
it('revisa uma data e envia somente a seleção disponível para o destino escolhido',async()=>{
 vi.mocked(apiRequest).mockImplementation(async(path,method)=>method==='POST'?{sent:1,errors:[]}:{date:'2026-10-01',hours:3,projects:[{name:'Cliente',hours:3}],without_hours:[],entries:[{id:1,task_id:1,task_title:'Planejar',hours:1,note:'Trabalho',created_at:'2026-10-01',project_name:'Cliente',editable:true,integrations:[{provider:'jira',remote:'ION-1',state:'pending',sendable:true}]},{id:2,task_id:1,task_title:'Validar',hours:2,note:'',created_at:'2026-10-01',project_name:'Cliente',editable:false,integrations:[{provider:'jira',remote:'ION-1',state:'uncertain',sendable:false}]}]});
 vi.spyOn(window,'confirm').mockReturnValue(true);const user=userEvent.setup(),edit=vi.fn();render(<DailyTimeReview onEdit={edit} onTask={vi.fn()} onChanged={vi.fn()}/>);
 await screen.findByText('Planejar · 1h');const date=screen.getByLabelText('Data do trabalho');fireEvent.change(date,{target:{value:'2026-10-01'}});
 await waitFor(()=>expect(apiRequest).toHaveBeenCalledWith('/time-review?date=2026-10-01'));
 await user.click(screen.getByRole('button',{name:'Selecionar disponíveis'}));expect(screen.getByRole('button',{name:'Enviar ao Jira (1)'})).toBeEnabled();expect(screen.getByRole('button',{name:'Enviar ao Runrun.it (0)'})).toBeDisabled();
 await user.click(screen.getByRole('button',{name:'Enviar ao Jira (1)'}));await waitFor(()=>expect(apiRequest).toHaveBeenCalledWith('/integrations/jira/hours/send','POST',{entry_ids:[1]}));
 expect(screen.getAllByRole('button',{name:'Editar horas'})).toHaveLength(1);
});
