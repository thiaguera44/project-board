import { useState } from 'react';
import { useInterfacePreference } from './InterfacePreferences';
import { emptyTaskFilter, type TaskFilter } from './taskFilters';
import type { Board } from './types';

export default function SavedFiltersPanel({filter,board,onApply}:{filter:TaskFilter;board:Board;onApply:(filter:TaskFilter)=>void}){
 const [saved,setSaved]=useInterfacePreference('savedFilters');
 const [name,setName]=useState(''),[selected,setSelected]=useState(''),[message,setMessage]=useState('');
 const missing=filter.project&&!board.projects.some(p=>String(p.id)===filter.project)||filter.labelFilter&&!board.labels.some(l=>String(l.id)===filter.labelFilter);
 function save(){const trimmed=name.trim();if(!trimmed)return;if(saved.some(item=>item.name.toLocaleLowerCase('pt-BR')===trimmed.toLocaleLowerCase('pt-BR'))){setMessage('Já existe um filtro com este nome. Escolha outro nome.');return}const id=crypto.randomUUID();setSaved([...saved,{...filter,id,name:trimmed}]);setSelected(id);setName('');setMessage('Filtro salvo.');}
 return <details className="quick-filters saved-filters"><summary>Filtros salvos</summary>
  <div className="saved-filter-shortcuts">{[['mine','Minhas tarefas'],['overdue','Atrasadas'],['pending_runrun','Horas pendentes no Runrun.it'],['pending_jira','Horas pendentes no Jira']].map(([value,label])=><button type="button" key={value} aria-pressed={filter.specialFilter===value} onClick={()=>onApply({...emptyTaskFilter,specialFilter:value})}>{label}</button>)}</div>
  <label>Projeto<select value={filter.project} onChange={e=>onApply({...filter,project:e.target.value})}><option value="">Todos os projetos</option>{board.projects.map(p=><option value={p.id} key={p.id}>{p.name}</option>)}</select></label>
  <label>Responsável<input maxLength={80} value={filter.assigneeFilter} placeholder="Nome exato" onChange={e=>onApply({...filter,assigneeFilter:e.target.value})}/></label>
  <label>Condição<select value={filter.specialFilter} onChange={e=>onApply({...filter,specialFilter:e.target.value})}><option value="">Todas as tarefas</option><option value="mine">Minhas tarefas</option><option value="overdue">Atrasadas</option><option value="pending_runrun">Horas pendentes no Runrun.it</option><option value="pending_jira">Horas pendentes no Jira</option></select></label>
  <label>Nome do novo filtro<input maxLength={60} value={name} onChange={e=>setName(e.target.value)} placeholder="Ex.: Entregas do cliente"/></label>
  <button type="button" disabled={!name.trim()||saved.length>=30} onClick={save}>Salvar filtros atuais</button>
  <small>Inclui a busca, projeto, prioridade, status, etiqueta, responsável e condição.</small>
  <label>Filtro salvo<select value={selected} onChange={e=>{setSelected(e.target.value);setMessage('')}}><option value="">Selecione um filtro</option>{saved.map(item=><option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
  <div className="saved-filter-actions"><button type="button" disabled={!selected} onClick={()=>{const item=saved.find(row=>row.id===selected);if(item){if(item.project&&!board.projects.some(p=>String(p.id)===item.project)||item.labelFilter&&!board.labels.some(l=>String(l.id)===item.labelFilter)){setMessage('Este filtro usa um projeto ou uma etiqueta indisponível. Salve uma nova combinação.');return}onApply(item);setMessage('Filtro aplicado.')}}}>Aplicar</button><button type="button" disabled={!selected} onClick={()=>{if(confirm('Remover este filtro salvo? As tarefas serão preservadas.')){setSaved(saved.filter(item=>item.id!==selected));setSelected('');setMessage('Filtro removido.')}}}>Remover</button></div>
  {missing&&<p role="status">O projeto ou a etiqueta deste filtro não está disponível.</p>}
  {message&&<p role="status">{message}</p>}
 </details>;
}
