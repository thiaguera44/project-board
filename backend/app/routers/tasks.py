"""Tasks API routes."""
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.task_rules import dependency_change_creates_cycle, next_recurrence_date
from app.models import ActiveTimer, Attachment, ChecklistItem, Label, Project, Task, TaskComment, TaskDependency, TaskLabel
from app.schemas import TaskInput, TaskDeadlineInput, TaskOrderInput

from app.trash_service import preserve_task
from app.task_history import record_links
from app import database as db
from app.serialization import dump

router = APIRouter()

def dependency_cycle(session, task_id:int, dependency_ids:list[int]):
    links=[(link.task_id,link.depends_on_id) for link in session.scalars(select(TaskDependency))]
    return dependency_change_creates_cycle(links,task_id,dependency_ids)

def save_task(data,task_id=None):
    status_changed=False
    with Session(db.engine) as s:
        project=s.get(Project,data.project_id)
        if not project or project.is_archived: raise HTTPException(404,'Projeto não encontrado')
        label_ids=list(dict.fromkeys(data.label_ids))
        dependency_ids=list(dict.fromkeys(data.dependency_ids))
        if any(not s.get(Label,label_id) for label_id in label_ids):
            raise HTTPException(422,'Uma das etiquetas selecionadas não existe.')
        if any(not s.get(Task,dependency_id) for dependency_id in dependency_ids):
            raise HTTPException(422,'Uma das tarefas dependentes não existe.')
        row=s.get(Task,task_id) if task_id else Task()
        if row is None: raise HTTPException(404,'Tarefa não encontrada')
        if task_id and (task_id in dependency_ids or dependency_cycle(s,task_id,dependency_ids)):
            raise HTTPException(422,'Esta dependência criaria um ciclo entre as tarefas.')
        if data.status=='done' and any(s.get(Task,dependency_id).status!='done' for dependency_id in dependency_ids):
            raise HTTPException(409,'Conclua as tarefas das quais esta depende antes de finalizá-la.')
        if data.recurrence != 'none' and not data.due_date:
            raise HTTPException(422,'Informe um prazo para usar a recorrência.')
        if data.recurrence_end and data.due_date and data.recurrence_end < data.due_date:
            raise HTTPException(422,'A data final da recorrência deve ser igual ou posterior ao prazo.')
        create_next = bool(task_id and row.status != 'done' and data.status == 'done' and data.recurrence != 'none')
        source_checklist = list(s.scalars(select(ChecklistItem).where(ChecklistItem.task_id==task_id))) if create_next else []
        status_changed=bool(task_id and row.status!=data.status)
        # Status moves are recorded by the task audit (task_activity); see workspace.movements.
        finished_entry=None
        values=data.model_dump(); values.pop('label_ids',None); values.pop('dependency_ids',None)
        values['due_date']=data.due_date.isoformat() if data.due_date else ''
        values['recurrence_end']=data.recurrence_end.isoformat() if data.recurrence_end else ''
        for k,v in values.items(): setattr(row,k,v)
        s.add(row); s.flush()
        if status_changed and data.status=='done':
            # Rule: a finished task does not keep accumulating time.
            timer=s.scalar(select(ActiveTimer).where(ActiveTimer.task_id==row.id))
            if timer:
                from app.routers.time_entries import finish_timer
                finished_entry=finish_timer(s,timer,row)
        old_labels=sorted(link.label_id for link in s.scalars(select(TaskLabel).where(TaskLabel.task_id==row.id)))
        old_dependencies=sorted(link.depends_on_id for link in s.scalars(select(TaskDependency).where(TaskDependency.task_id==row.id)))
        record_links(s,row,'label_ids',old_labels,sorted(label_ids))
        record_links(s,row,'dependency_ids',old_dependencies,sorted(dependency_ids))
        for link in s.scalars(select(TaskLabel).where(TaskLabel.task_id==row.id)):
            s.delete(link)
        s.flush()
        s.add_all(TaskLabel(task_id=row.id,label_id=label_id) for label_id in label_ids)
        for link in s.scalars(select(TaskDependency).where(TaskDependency.task_id==row.id)):
            s.delete(link)
        s.flush()
        s.add_all(TaskDependency(task_id=row.id,depends_on_id=dependency_id) for dependency_id in dependency_ids)
        if create_next and data.due_date:
            next_due = next_recurrence_date(data.due_date, data.recurrence)
            if next_due and (not data.recurrence_end or next_due <= data.recurrence_end):
                next_task = Task(
                    title=data.title, project_id=data.project_id, status='todo', priority=data.priority,
                    assignee=data.assignee, due_date=next_due.isoformat(), estimated_hours=data.estimated_hours,
                    is_archived=False, recurrence=data.recurrence,
                    recurrence_end=data.recurrence_end.isoformat() if data.recurrence_end else '',
                )
                s.add(next_task); s.flush()
                s.add_all(TaskLabel(task_id=next_task.id,label_id=label_id) for label_id in label_ids)
                s.add_all(TaskDependency(task_id=next_task.id,depends_on_id=dependency_id) for dependency_id in dependency_ids)
                created_at=datetime.now(timezone.utc).isoformat()
                s.add_all(ChecklistItem(task_id=next_task.id,title=item.title,is_done=False,created_at=created_at) for item in source_checklist)
        s.commit(); s.refresh(row);saved_id=row.id
        finished_entry_id=finished_entry.id if finished_entry else None
        result={**dump(row),'label_ids':label_ids,'dependency_ids':dependency_ids}
    if finished_entry_id:
        from app.jira_service import auto_hours
        auto_hours(finished_entry_id)
    if status_changed:
        from app.jira_service import auto_status
        auto_status(saved_id)
        with Session(db.engine) as s: result.update(dump(s.get(Task,saved_id)))
    return result

@router.put('/api/tasks/order')
def reorder_tasks(data:TaskOrderInput):
    """Persist the manual Kanban order: the listed tasks get positions 1..n."""
    ids=list(dict.fromkeys(data.task_ids))
    with Session(db.engine) as s:
        rows={row.id:row for row in s.scalars(select(Task).where(Task.id.in_(ids)))}
        if len(rows)!=len(ids): raise HTTPException(422,'Uma das tarefas informadas não existe.')
        s.info['skip_task_history']=True  # ordering is not a content change
        for index,task_id in enumerate(ids,start=1): rows[task_id].position=index
        s.commit()
    return {'ok':True,'count':len(ids)}

@router.post('/api/tasks',status_code=201)
def create_task(data:TaskInput): return save_task(data)

@router.put('/api/tasks/{task_id}')
def update_task(task_id:int,data:TaskInput): return save_task(data,task_id)

@router.patch('/api/tasks/{task_id}/deadline')
def update_task_deadline(task_id:int,data:TaskDeadlineInput):
    with Session(db.engine) as s:
        row=s.get(Task,task_id)
        project=s.get(Project,row.project_id) if row else None
        if not row or row.is_archived or not project or project.is_archived:
            raise HTTPException(404,'Tarefa não encontrada')
        value=data.due_date.isoformat() if data.due_date else ''
        if row.recurrence!='none' and not value:
            raise HTTPException(422,'Informe um prazo para usar a recorrência.')
        if row.recurrence_end and value and value>row.recurrence_end:
            raise HTTPException(422,'O prazo deve ser igual ou anterior ao fim da recorrência.')
        row.due_date=value
        s.commit();s.refresh(row)
        return dump(row)

@router.delete('/api/tasks/{task_id}')
def delete_task(task_id:int):
    with Session(db.engine) as s:
        row=s.get(Task,task_id)
        if not row: raise HTTPException(404,'Tarefa não encontrada')
        timer=s.scalar(select(ActiveTimer).where(ActiveTimer.task_id==task_id))
        if timer: raise HTTPException(409,'Pare ou descarte o cronômetro antes de excluir esta tarefa.')
        preserve_task(s,row)
        for item in s.scalars(select(ChecklistItem).where(ChecklistItem.task_id==task_id)):
            s.delete(item)
        for comment in s.scalars(select(TaskComment).where(TaskComment.task_id==task_id)):
            s.delete(comment)
        attachment_paths=[]
        for attachment in s.scalars(select(Attachment).where(Attachment.task_id==task_id)):
            attachment_paths.append(db.attachments_dir/attachment.stored_name);s.delete(attachment)
        for link in s.scalars(select(TaskLabel).where(TaskLabel.task_id==task_id)):
            s.delete(link)
        for link in s.scalars(select(TaskDependency).where((TaskDependency.task_id==task_id)|(TaskDependency.depends_on_id==task_id))):
            s.delete(link)
        s.flush()
        s.delete(row); s.commit()
        return {'ok':True}
@router.post('/api/tasks/{task_id}/archive')
def archive_task(task_id:int):
    with Session(db.engine) as s:
        row=s.get(Task,task_id)
        if not row: raise HTTPException(404,'Tarefa não encontrada')
        if s.scalar(select(ActiveTimer).where(ActiveTimer.task_id==task_id)):
            raise HTTPException(409,'Pare ou descarte o cronômetro antes de arquivar esta tarefa.')
        row.is_archived=True; s.commit()
        return {'ok':True}
@router.post('/api/tasks/{task_id}/restore')
def restore_task(task_id:int):
    with Session(db.engine) as s:
        row=s.get(Task,task_id)
        if not row: raise HTTPException(404,'Tarefa não encontrada')
        project=s.get(Project,row.project_id)
        if not project or project.is_archived:
            raise HTTPException(409,'Restaure o projeto desta tarefa primeiro.')
        row.is_archived=False; s.commit()
        return {'ok':True}

