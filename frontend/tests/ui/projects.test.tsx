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
});
