import { it,expect,vi } from 'vitest';
import { render,screen,within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ProgressiveTasks from '../../src/ProgressiveTasks';
import TaskTable from '../../src/TaskTable';
import { task } from './fixture';

it('expande cada coluna de forma independente, reduz e reinicia ao trocar filtros',async()=>{
 const user=userEvent.setup(),items=Array.from({length:12},(_,i)=>i+1);
 const content=(resetKey:string)=><><section aria-label="A fazer"><ProgressiveTasks items={items} step={5} resetKey={resetKey} label="A fazer">{rows=><ul>{rows.map(i=><li key={i}>Tarefa {i}</li>)}</ul>}</ProgressiveTasks></section><section aria-label="Fazendo"><ProgressiveTasks items={items} step={5} resetKey={resetKey} label="Fazendo">{rows=><ul>{rows.map(i=><li key={i}>Tarefa {i}</li>)}</ul>}</ProgressiveTasks></section></>;
 const {rerender}=render(content('todos'));const todo=within(screen.getByRole('region',{name:'A fazer'})),doing=within(screen.getByRole('region',{name:'Fazendo'}));
 expect(todo.getAllByRole('listitem')).toHaveLength(5);await user.click(todo.getByRole('button',{name:'Mais tarefas em A fazer'}));expect(todo.getAllByRole('listitem')).toHaveLength(10);expect(doing.getAllByRole('listitem')).toHaveLength(5);
 await user.click(todo.getByRole('button',{name:'Mais tarefas em A fazer'}));expect(todo.getAllByRole('listitem')).toHaveLength(12);expect(todo.queryByRole('button',{name:'Mais tarefas em A fazer'})).not.toBeInTheDocument();
 await user.click(todo.getByRole('button',{name:'Reduzir tarefas em A fazer'}));expect(todo.getAllByRole('listitem')).toHaveLength(5);
 await user.click(todo.getByRole('button',{name:'Mais tarefas em A fazer'}));rerender(content('cliente'));expect(todo.getAllByRole('listitem')).toHaveLength(5);rerender(content('todos'));expect(todo.getAllByRole('listitem')).toHaveLength(5);
});
it('limita a tabela a oito tarefas e mantém o acesso à edição após expandir',async()=>{
 const user=userEvent.setup(),edit=vi.fn(),tasks=Array.from({length:10},(_,i)=>task(i+1,`Entrega ${i+1}`));
 render(<TaskTable tasks={tasks} projectName={()=>'Cliente'} taskHours={()=>0} onEdit={edit}/>);
 expect(screen.getAllByRole('row')).toHaveLength(9);expect(screen.queryByRole('button',{name:'Editar Entrega 10'})).not.toBeInTheDocument();
 await user.click(screen.getByRole('button',{name:'Mais tarefas em Tarefas e prazos'}));await user.click(screen.getByRole('button',{name:'Editar Entrega 10'}));expect(edit).toHaveBeenCalledWith(tasks[9]);
 await user.click(screen.getByRole('button',{name:'Reduzir tarefas em Tarefas e prazos'}));expect(screen.getAllByRole('row')).toHaveLength(9);
});
