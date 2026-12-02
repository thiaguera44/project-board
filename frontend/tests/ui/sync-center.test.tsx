import { it,expect,vi } from 'vitest';
import { render,screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { apiRequest } from '../../src/api';
import SyncCenter from '../../src/SyncCenter';
vi.mock('../../src/api',()=>({apiRequest:vi.fn()}));
it('mostra somente o Jira e abre a tarefa de uma pendência',async()=>{
 const common={task_id:1,task_title:'Entrega',project_name:'Cliente',remote:'ION-123',kind:'hours',state:'pending',hours:1,created_at:'2026-10-07',editable:true,connected:true};
 vi.mocked(apiRequest).mockResolvedValue({providers:[{id:'jira',configured:true,last_operation:'',counts:{pending:1,failed:0,uncertain:0,sent:0}}],rows:[{...common,id:'jira-1',provider:'jira'}]});
 const open=vi.fn(),user=userEvent.setup();render(<SyncCenter onTask={open} onSettings={vi.fn()} onChanged={vi.fn()}/>);expect(await screen.findByText('Entrega')).toBeInTheDocument();expect(screen.getByText('ION-123')).toBeInTheDocument();expect(screen.queryByText(/Runrun\.it/)).not.toBeInTheDocument();await user.click(screen.getByRole('button',{name:'Abrir tarefa'}));expect(open).toHaveBeenCalledWith(1);
});
