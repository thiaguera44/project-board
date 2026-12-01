import { beforeEach,it,expect,vi } from 'vitest';
import { render,screen,within,waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { InterfacePreferencesProvider } from '../../src/InterfacePreferences';
import AppSidebar from '../../src/AppSidebar';
import LayoutPreferences from '../../src/LayoutPreferences';
import { apiRequest } from '../../src/api';
import { useState } from 'react';
import FilterPanel from '../../src/FilterPanel';
import DashboardWidget from '../../src/DashboardWidget';
import KanbanTaskCard from '../../src/KanbanTaskCard';
import { board,task } from './fixture';
import { emptyTaskFilter } from '../../src/taskFilters';
vi.mock('../../src/api',()=>({apiRequest:vi.fn()}));
beforeEach(()=>vi.mocked(apiRequest).mockResolvedValue({}));
it('recolhe grupos e mantém as telas favoritas acessíveis com preferências salvas',async()=>{
 const user=userEvent.setup(),navigate=vi.fn();render(<InterfacePreferencesProvider><AppSidebar savedFilters={null} page="Dashboard" boardName="Meu quadro" profileName="Ana" taskCount={12} labels={[]} priority="" status="" labelFilter="" onPage={navigate} onCustomize={vi.fn()} onProfile={vi.fn()} onPriority={vi.fn()} onStatus={vi.fn()} onLabel={vi.fn()} onClear={vi.fn()} initials={()=>'A'}/></InterfacePreferencesProvider>);
 await user.click(await screen.findByRole('button',{name:'Adicionar Dashboard aos favoritos'}));await user.click(screen.getByRole('button',{name:'Mais',exact:true}));
 expect(within(screen.getByRole('region',{name:'Mais'})).queryByRole('button',{name:'Dashboard'})).not.toBeInTheDocument();
 expect(screen.getByRole('button',{name:'Tarefas 12'})).toBeInTheDocument();
 await user.click(within(screen.getByRole('region',{name:'Favoritos'})).getByRole('button',{name:'Dashboard'}));expect(navigate).toHaveBeenCalledWith('Dashboard');
 await waitFor(()=>expect(apiRequest).toHaveBeenCalledWith('/preferences','PUT',expect.objectContaining({favorites:['Dashboard'],navGroups:{Acompanhamento:false}})));
});
it('aplica filtros pelo painel e permite limpar a seleção',async()=>{
 const user=userEvent.setup();function Wrapper(){const [filter,setFilter]=useState(emptyTaskFilter);return <><output>{filter.priority||'Sem prioridade'}</output><FilterPanel board={board()} filter={filter} onChange={setFilter} onClose={vi.fn()}/></>}
 render(<InterfacePreferencesProvider><Wrapper/></InterfacePreferencesProvider>);
 await user.selectOptions(await screen.findByRole('combobox',{name:'Prioridade'}),'high');expect(screen.getByRole('status')).toHaveTextContent('high');
 await user.click(screen.getByRole('button',{name:'Limpar filtros'}));expect(screen.getByRole('combobox',{name:'Prioridade'})).toHaveValue('');
});
it('oculta painéis escolhidos e detalhes dos cartões mantendo os controles de tempo',async()=>{
 vi.mocked(apiRequest).mockResolvedValue({cardFields:{due:false,assignee:false,estimate:true},cardMode:'compact',dashboardHidden:['Horas por projeto']});
 render(<InterfacePreferencesProvider><DashboardWidget name="Horas por projeto"><section>Gráfico oculto</section></DashboardWidget><DashboardWidget name="Progresso do trabalho"><section>Progresso visível</section></DashboardWidget><KanbanTaskCard task={task()} projectName="Cliente" labels={[]} checklist={[]} commentCount={0} pending={[]} timerSeconds={0} busy={false} onEdit={vi.fn()} onHours={vi.fn()} onStart={vi.fn()} onPause={vi.fn()} onResume={vi.fn()} onStop={vi.fn()}/></InterfacePreferencesProvider>);
 await screen.findByText('Progresso visível');expect(screen.queryByText('Gráfico oculto')).not.toBeInTheDocument();expect(screen.getByText('Estimativa · 2h')).toBeInTheDocument();expect(screen.queryByTitle('Ana')).not.toBeInTheDocument();expect(screen.getByRole('button',{name:'Iniciar'})).toBeEnabled();expect(screen.getByRole('button',{name:'Registrar horas'})).toBeEnabled();
});
it('salva informações dos cartões, densidade e a organização do dashboard',async()=>{
 const user=userEvent.setup();render(<InterfacePreferencesProvider><LayoutPreferences/></InterfacePreferencesProvider>);
 await user.click(await screen.findByText('Visualização e organização'));await user.selectOptions(screen.getByRole('combobox',{name:'Densidade'}),'compact');await user.selectOptions(screen.getByRole('combobox',{name:'Cartões do Kanban'}),'compact');await user.click(screen.getByRole('checkbox',{name:'Prazo'}));await user.click(screen.getByRole('checkbox',{name:'Atrasadas'}));await user.click(screen.getByRole('button',{name:'Subir Concluídas'}));
 await waitFor(()=>expect(apiRequest).toHaveBeenCalledWith('/preferences','PUT',expect.objectContaining({density:'compact',cardMode:'compact',cardFields:expect.objectContaining({due:false}),dashboardHidden:['Atrasadas'],dashboardOrder:expect.arrayContaining(['Concluídas'])})));
 await user.click(screen.getByRole('button',{name:'Restaurar visualização padrão'}));expect(screen.getByRole('checkbox',{name:'Prazo'})).toBeChecked();expect(screen.getByRole('checkbox',{name:'Atrasadas'})).toBeChecked();
});
