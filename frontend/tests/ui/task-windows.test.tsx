import { it,expect } from 'vitest';
import { render,screen,within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import TaskEditorSection from '../../src/TaskEditorSection';

it('preserva escolhas e rascunhos ao fechar a janela e inclui os valores no formulário principal',async()=>{
 const user=userEvent.setup();let values:FormData|undefined;
 render(<form aria-label="Tarefa" onSubmit={event=>{event.preventDefault();values=new FormData(event.currentTarget)}}><TaskEditorSection title="Etiquetas" count={2}><label><input type="checkbox" name="label_ids" value="7"/>Cliente</label><label>Observação<input name="note" defaultValue=""/></label></TaskEditorSection><button>Salvar tarefa</button></form>);
 const launcher=screen.getByRole('button',{name:'Abrir Etiquetas'});await user.click(launcher);
 const dialog=screen.getByRole('dialog',{name:'Etiquetas'});await user.click(within(dialog).getByRole('checkbox'));await user.type(within(dialog).getByRole('textbox'),'Rascunho preservado');await user.click(within(dialog).getByRole('button',{name:'Voltar à tarefa'}));
 expect(launcher).toHaveFocus();expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
 await user.click(launcher);expect(screen.getByRole('checkbox')).toBeChecked();expect(screen.getByRole('textbox')).toHaveValue('Rascunho preservado');await user.click(screen.getByRole('button',{name:'Fechar Etiquetas'}));
 await user.click(screen.getByRole('button',{name:'Salvar tarefa'}));expect(values?.getAll('label_ids')).toEqual(['7']);expect(values?.get('note')).toBe('Rascunho preservado');
});
