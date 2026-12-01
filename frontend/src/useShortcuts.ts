import { useEffect, useRef } from 'react';

export type ShortcutActions={
 onNewTask:()=>void;
 onSearch:()=>void;
 onHelp:()=>void;
 /** Start, pause or resume the timer of the task the focus is on. */
 onToggleTimer:(taskId:number)=>void;
 /** Shortcuts stay off while a dialog is open. */
 disabled:boolean;
};

const typing=(target:EventTarget|null)=>target instanceof HTMLElement&&(target.isContentEditable||['INPUT','TEXTAREA','SELECT'].includes(target.tagName));

/** Keyboard shortcuts: N new task, / search, T timer of the focused task, ? help. */
export default function useShortcuts(actions:ShortcutActions){
 const current=useRef(actions);
 current.current=actions;
 useEffect(()=>{
  function onKey(event:KeyboardEvent){
   const now=current.current;
   if(now.disabled||event.ctrlKey||event.metaKey||event.altKey||typing(event.target)||document.querySelector('dialog[open],[role="dialog"]'))return;
   const key=event.key.toLowerCase();
   if(key==='n'){event.preventDefault();now.onNewTask();}
   else if(key==='/'){event.preventDefault();now.onSearch();}
   else if(key==='?'){event.preventDefault();now.onHelp();}
   else if(key==='t'){
    const holder=(document.activeElement as HTMLElement|null)?.closest<HTMLElement>('[data-kanban-task],[data-task-row]');
    const id=Number(holder?.dataset.kanbanTask||holder?.dataset.taskRow);
    if(id){event.preventDefault();now.onToggleTimer(id);}
   }
  }
  window.addEventListener('keydown',onKey);
  return()=>window.removeEventListener('keydown',onKey);
 },[]);
}

export const shortcutList:[string,string][]=[
 ['N','Nova tarefa'],
 ['/','Buscar projetos e tarefas'],
 ['T','Iniciar, pausar ou retomar o cronômetro da tarefa em foco (Tab até o cartão ou a linha)'],
 ['?','Mostrar estes atalhos'],
 ['Esc','Fechar a janela aberta'],
];
