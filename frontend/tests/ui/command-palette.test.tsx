import { it,expect,vi } from 'vitest';
import { render,screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import CommandPalette,{ filterCommands,type Command } from '../../src/CommandPalette';
const cmd=(id:string,group:string,label:string,extra:Partial<Command>={}):Command=>({id,group,label,run:vi.fn(),...extra});
it('busca sem acento, por todas as palavras e mantém a ordem dos grupos',()=>{
 const list=[cmd('a','Ações','Nova tarefa'),cmd('p','Páginas','Revisão diária',{hint:'Horas'}),cmd('t1','Tarefas','Ajustar integração',{hint:'Cliente ION',keywords:'ION-42'}),cmd('t2','Tarefas','Revisar proposta')];
 expect(filterCommands(list,'revisao').map(c=>c.id)).toEqual(['p']);
 expect(filterCommands(list,'ion-42').map(c=>c.id)).toEqual(['t1']);
 expect(filterCommands(list,'ajustar cliente').map(c=>c.id)).toEqual(['t1']);
 expect(filterCommands(list,'').map(c=>c.id)).toEqual(['a','p','t1','t2']);
 const many=Array.from({length:10},(_,i)=>cmd('x'+i,'Tarefas','Tarefa '+i));
 expect(filterCommands(many,'tarefa',6)).toHaveLength(6);
});
it('navega com as setas e abre com Enter',async()=>{
 const first=cmd('a','Ações','Nova tarefa'),second=cmd('b','Ações','Novo projeto'),onClose=vi.fn(),user=userEvent.setup();
 render(<CommandPalette commands={[first,second]} onClose={onClose}/>);
 const input=screen.getByRole('combobox',{name:'Buscar páginas, ações, tarefas e projetos'});
 expect(input).toHaveFocus();
 await user.keyboard('{ArrowDown}');
 expect(screen.getByRole('option',{name:'Novo projeto'})).toHaveAttribute('aria-selected','true');
 await user.keyboard('{Enter}');
 expect(onClose).toHaveBeenCalled();expect(second.run).toHaveBeenCalled();expect(first.run).not.toHaveBeenCalled();
 await user.type(input,'xyz');
 expect(screen.getByText(/Nada encontrado/)).toBeInTheDocument();
});
