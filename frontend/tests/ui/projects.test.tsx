import { describe,it,expect,vi } from 'vitest';
import { render,screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ProjectsPage from '../../src/ProjectsPage';
import { board } from './fixture';

describe('Ações em massa dos projetos',()=>{
 it('remove todas as tarefas sem remover o projeto após confirmação',async()=>{
  const mutate=vi.fn().mockResolvedValue(undefined),user=userEvent.setup();vi.stubGlobal('confirm',vi.fn().mockReturnValue(true));
  render(<ProjectsPage board={board()} query="" setProject={vi.fn()} setPage={vi.fn()} setModal={vi.fn()} mutate={mutate}/>);
  await user.click(screen.getByRole('button',{name:'Remover todas as tarefas de Projeto de teste'}));
  expect(confirm).toHaveBeenCalledWith(expect.stringContaining('O projeto será mantido'));expect(mutate).toHaveBeenCalledWith('/projects/1/tasks','DELETE');
 });
 it('exclui projeto e tarefas juntos após confirmação',async()=>{
  const mutate=vi.fn().mockResolvedValue(undefined),user=userEvent.setup();vi.stubGlobal('confirm',vi.fn().mockReturnValue(true));
  render(<ProjectsPage board={board()} query="" setProject={vi.fn()} setPage={vi.fn()} setModal={vi.fn()} mutate={mutate}/>);
  await user.click(screen.getByRole('button',{name:'Excluir projeto e tarefas Projeto de teste'}));
  expect(confirm).toHaveBeenCalledWith(expect.stringContaining('vínculo de importação removido'));expect(mutate).toHaveBeenCalledWith('/projects/1/with-tasks','DELETE');
 });
 it('seleciona vários projetos e exclui de uma vez só os visíveis',async()=>{
  const data=board();data.projects.push({id:2,name:'Cliente B',description:'',is_archived:false},{id:3,name:'Outro',description:'',is_archived:false});data.tasks.push({...data.tasks[0],id:3,project_id:2});
  const mutate=vi.fn().mockResolvedValue(true),user=userEvent.setup();vi.stubGlobal('confirm',vi.fn().mockReturnValue(true));
  const view=render(<ProjectsPage board={data} query="" setProject={vi.fn()} setPage={vi.fn()} setModal={vi.fn()} mutate={mutate}/>);
  expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
  await user.click(screen.getByRole('button',{name:'Selecionar projetos'}));
  await user.click(screen.getByRole('checkbox',{name:'Selecionar Projeto de teste'}));await user.click(screen.getByRole('checkbox',{name:'Selecionar Cliente B'}));
  expect(screen.getByText('2 selecionado(s) · 3 tarefa(s)')).toBeInTheDocument();
  await user.click(screen.getByRole('button',{name:/Excluir selecionados/}));
  expect(confirm).toHaveBeenCalledWith(expect.stringContaining('Mover 2 projeto(s) e 3 tarefa(s) para a lixeira'));
  expect(mutate).toHaveBeenCalledWith('/projects/bulk-delete','POST',{ids:[1,2]});
  expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
  // A project hidden by the search is never included, even if it was selected before.
  view.rerender(<ProjectsPage board={data} query="cliente" setProject={vi.fn()} setPage={vi.fn()} setModal={vi.fn()} mutate={mutate}/>);
  await user.click(screen.getByRole('button',{name:'Selecionar projetos'}));await user.click(screen.getByRole('button',{name:'Selecionar todos (1)'}));
  await user.click(screen.getByRole('button',{name:/Excluir selecionados/}));
  expect(mutate).toHaveBeenLastCalledWith('/projects/bulk-delete','POST',{ids:[2]});
 });
 it('mantém a seleção quando a exclusão é recusada',async()=>{
  const mutate=vi.fn().mockResolvedValue(false),user=userEvent.setup();vi.stubGlobal('confirm',vi.fn().mockReturnValue(true));
  render(<ProjectsPage board={board()} query="" setProject={vi.fn()} setPage={vi.fn()} setModal={vi.fn()} mutate={mutate}/>);
  await user.click(screen.getByRole('button',{name:'Selecionar projetos'}));await user.click(screen.getByRole('checkbox',{name:'Selecionar Projeto de teste'}));
  await user.click(screen.getByRole('button',{name:/Excluir selecionados/}));
  expect(screen.getByRole('checkbox',{name:'Selecionar Projeto de teste'})).toBeChecked();
 });
});
