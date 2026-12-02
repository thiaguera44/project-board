export type ProjectStatus='planned'|'active'|'waiting'|'done';
/** Jira status kept from the last look: name, Jira category and the local column it means. */
export type JiraStatusInfo={id:string;name:string;category:string;column?:string};
export type Project={id:number;name:string;description:string;is_archived:boolean;status?:ProjectStatus;priority?:string;start_date?:string;due_date?:string;jira?:{epic_key:string;site:string;project_key:string;jira_status:JiraStatusInfo|null}|null};
export type Task={jira?:{issue_key:string;site:string;origin:string;status_error:string;jira_status?:JiraStatusInfo|null}|null;id:number;title:string;project_id:number;status:string;priority:string;assignee:string;due_date:string;estimated_hours:number;is_archived:boolean;recurrence:'none'|'daily'|'weekly'|'monthly';recurrence_end:string;completed_at?:string;position?:number|null;label_ids:number[];dependency_ids:number[]};
export type Entry={jira_state?:string;id:number;task_id:number;task_title:string;hours:number;note:string;created_at:string;work_date?:string;started_at?:string|null;finished_at?:string|null};
export type Movement={id:number;task_title:string;old_status:string;new_status:string;created_at:string};
export type ActiveTimer={task_id:number;started_at:string;elapsed_seconds:number;paused_at:string|null;session_started_at?:string;task_title?:string};
export type ChecklistItem={id:number;task_id:number;title:string;is_done:boolean;created_at:string};
export type TaskComment={id:number;task_id:number;author:string;content:string;created_at:string};
export type Attachment={id:number;task_id:number;original_name:string;stored_name:string;size:number;created_at:string};
export type BoardLabel={id:number;name:string;color:string};
export type Board={projects:Project[];tasks:Task[];archived_projects:Project[];archived_tasks:Task[];checklist_items:ChecklistItem[];comments:TaskComment[];attachments:Attachment[];labels:BoardLabel[];entries:Entry[];history:Movement[];active_timers:ActiveTimer[]};
export type Settings={board_name:string;theme:'azul'|'verde'|'roxo'|'terracota'|'grafite';appearance:'light'|'dark';notifications_enabled:boolean;wip_limit?:number;timer_reminder_hours?:number};
/** Local calendar day of an hours entry (work_date; older data falls back to the stored date). */
export const entryDay=(entry:{work_date?:string;created_at:string})=>entry.work_date||entry.created_at.slice(0,10);
