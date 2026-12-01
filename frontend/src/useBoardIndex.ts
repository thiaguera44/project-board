import { useMemo } from 'react';
import type { ActiveTimer, Attachment, Board, ChecklistItem, Project, Task, TaskComment } from './types';

/**
 * Lookup tables built once per board load.
 *
 * Before, every card render filtered the full lists (entries, checklist, comments…)
 * for its own task: with T tasks and E entries that is T×E work on each render.
 * Grouping once makes every lookup a constant-time Map access.
 */
export type BoardIndex={
 hoursByTask:Map<number,number>;
 projectsById:Map<number,Project>;
 tasksById:Map<number,Task>;
 timersByTask:Map<number,ActiveTimer>;
 checklistByTask:Map<number,ChecklistItem[]>;
 commentsByTask:Map<number,TaskComment[]>;
 attachmentsByTask:Map<number,Attachment[]>;
};

function groupByTask<T extends {task_id:number}>(rows:T[]){
 const groups=new Map<number,T[]>();
 for(const row of rows){const list=groups.get(row.task_id);if(list)list.push(row);else groups.set(row.task_id,[row]);}
 return groups;
}

export function buildBoardIndex(board:Board):BoardIndex{
 const hoursByTask=new Map<number,number>();
 for(const entry of board.entries)hoursByTask.set(entry.task_id,(hoursByTask.get(entry.task_id)||0)+entry.hours);
 return {
  hoursByTask,
  projectsById:new Map(board.projects.map(project=>[project.id,project])),
  tasksById:new Map(board.tasks.map(task=>[task.id,task])),
  timersByTask:new Map(board.active_timers.map(timer=>[timer.task_id,timer])),
  checklistByTask:groupByTask(board.checklist_items),
  commentsByTask:groupByTask(board.comments),
  attachmentsByTask:groupByTask(board.attachments),
 };
}

export default function useBoardIndex(board:Board){
 return useMemo(()=>buildBoardIndex(board),[board]);
}
