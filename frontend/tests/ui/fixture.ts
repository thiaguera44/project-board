import type { Board,Task } from '../../src/types';
import { emptyBoard } from '../../src/boardConfig';
export const task=(id=1,title='Entrega'):Task=>({id,title,project_id:1,status:'todo',priority:'medium',assignee:'Ana',due_date:'2026-10-20',estimated_hours:2,is_archived:false,recurrence:'none',recurrence_end:'',runrunit_id:null,runrunit_board_id:null,runrunit_task_title:'',runrunit_board_name:'',runrunit_origin:'',runrunit_last_synced_status:'',runrunit_status_error:'',label_ids:[],dependency_ids:[]});
export function board():Board{return {...structuredClone(emptyBoard),projects:[{id:1,name:'Projeto de teste',description:'',is_archived:false,runrunit_id:null}],tasks:[task(),task(2,'Revisão')]};}
