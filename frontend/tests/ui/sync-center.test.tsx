import { it,expect,vi } from 'vitest';
import { render,screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { apiRequest } from '../../src/api';
import SyncCenter from '../../src/SyncCenter';
vi.mock('../../src/api',()=>({apiRequest:vi.fn()}));
it('filtra as integrações e abre a tarefa de uma pendência',async()=>{
 const common={task_id:1,task_title:'Entrega',project_name:'Cliente',remote:'ION-123',kind:'hours',state:'pending',hours:1,created_at:'2026-10-07',editable:true,connected:true};
 vi.mocked(apiRequest).mockResolvedValue({providers:[],rows:[{...common,id:'jira-1',provider:'jira'},{...common,id:'runrun-1',provider:'runrun',task_title:'Revisão'}]});
 const open=vi.fn(),user=userEvent.setup();render(<SyncCenter onTask={open} onSettings={vi.fn()} onChanged={vi.fn()}/>);await screen.findByText('Jira · ION-123 · Entrega');await user.selectOptions(screen.getByRole('combobox',{name:'Integração'}),'jira');expect(screen.queryByText(/Runrun.it · ION-123 · Revisão/)).not.toBeInTheDocument();await user.click(screen.getByRole('button',{name:'Abrir tarefa'}));expect(open).toHaveBeenCalledWith(1);
});
