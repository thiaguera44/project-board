import { beforeEach,it,expect,vi } from 'vitest';
import { render,screen,within,waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { InterfacePreferencesProvider } from '../../src/InterfacePreferences';
import AppSidebar from '../../src/AppSidebar';
import LayoutPreferences from '../../src/LayoutPreferences';
import { apiRequest } from '../../src/api';
import { useState } from 'react';
import FilterPanel from '../../src/FilterPanel';
import KanbanTaskCard from '../../src/KanbanTaskCard';
import { board,task } from './fixture';
import { emptyTaskFilter } from '../../src/taskFilters';
vi.mock('../../src/api',()=>({apiRequest:vi.fn()}));
beforeEach(()=>vi.mocked(apiRequest).mockResolvedValue({}));
it('mostra as cinco áreas principais e leva cada uma à sua primeira tela',async()=>{
 const user=userEvent.setup(),navigate=vi.fn();render(<InterfacePreferencesProvider><AppSidebar page="Revisão diária" boardName="Meu quadro" profileName="Ana" taskCount={12} jiraPending={3} onPage={navigate} onCustomize={vi.fn()} onProfile={vi.fn()} initials={()=>'A'}/></InterfacePreferencesProvider>);
 const nav=within(await screen.findByRole('navigation',{name:'Navegação principal'}));
 expect(nav.getAllByRole('button').map(button=>button.textContent?.replace(/\d+$/,''))).toEqual(['Hoje','Tarefas','Horas','Projetos','Jira']);
 expect(nav.getByRole('button',{name:'Horas'})).toHaveAttribute('aria-current','page');
 expect(nav.getByRole('button',{name:'Tarefas 12'})).toBeInTheDocument();
 await user.click(nav.getByRole('button',{name:'Jira 3 pendentes'}));expect(navigate).toHaveBeenCalledWith('Integrações');
 await user.click(nav.getByRole('button',{name:'Tarefas 12'}));expect(navigate).toHaveBeenCalledWith('Quadro Kanban');
 await user.click(within(screen.getByRole('region',{name:'Configurações'})).getByRole('button',{name:'Lixeira'}));expect(navigate).toHaveBeenCalledWith('Lixeira');
});
it('aplica filtros pelo painel e permite limpar a seleção',async()=>{
 const user=userEvent.setup();function Wrapper(){const [filter,setFilter]=useState(emptyTaskFilter);return <><output>{filter.priority||'Sem prioridade'}</output><FilterPanel board={board()} filter={filter} onChange={setFilter} onClose={vi.fn()}/></>}
 render(<InterfacePreferencesProvider><Wrapper/></InterfacePreferencesProvider>);
 await user.selectOptions(await screen.findByRole('combobox',{name:'Prioridade'}),'high');expect(screen.getByRole('status')).toHaveTextContent('high');
 await user.click(screen.getByRole('button',{name:'Limpar filtros'}));expect(screen.getByRole('combobox',{name:'Prioridade'})).toHaveValue('');
});
it('oculta detalhes dos cartões mantendo os controles de tempo',async()=>{
 vi.mocked(apiRequest).mockResolvedValue({cardFields:{due:false,assignee:false,estimate:true},cardMode:'compact'});
 render(<InterfacePreferencesProvider><KanbanTaskCard task={task()} projectName="Cliente" labels={[]} checklist={[]} commentCount={0} pending={[]} timerSeconds={0} busy={false} onEdit={vi.fn()} onHours={vi.fn()} onStart={vi.fn()} onPause={vi.fn()} onResume={vi.fn()} onStop={vi.fn()}/></InterfacePreferencesProvider>);
 expect(await screen.findByText('Estimativa · 2h')).toBeInTheDocument();expect(screen.queryByTitle('Ana')).not.toBeInTheDocument();expect(screen.getByRole('button',{name:'Iniciar'})).toBeEnabled();expect(screen.getByRole('button',{name:'Registrar horas'})).toBeEnabled();
});
it('salva informações dos cartões e a densidade',async()=>{
 const user=userEvent.setup();render(<InterfacePreferencesProvider><LayoutPreferences/></InterfacePreferencesProvider>);
 await user.click(await screen.findByText('Visualização e organização'));await user.selectOptions(screen.getByRole('combobox',{name:'Visual'}),'classic');await user.selectOptions(screen.getByRole('combobox',{name:'Densidade'}),'compact');await user.selectOptions(screen.getByRole('combobox',{name:'Cartões do Kanban'}),'compact');await user.click(screen.getByRole('checkbox',{name:'Prazo'}));
 await waitFor(()=>expect(apiRequest).toHaveBeenCalledWith('/preferences','PUT',expect.objectContaining({visualStyle:'classic',density:'compact',cardMode:'compact',cardFields:expect.objectContaining({due:false})})));
 await user.click(screen.getByRole('button',{name:'Restaurar visualização padrão'}));expect(screen.getByRole('checkbox',{name:'Prazo'})).toBeChecked();expect(screen.getByRole('combobox',{name:'Visual'})).toHaveValue('tech');expect(screen.queryByRole('checkbox',{name:'Etiquetas'})).not.toBeInTheDocument();
});
