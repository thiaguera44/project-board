"""Projects API routes."""
from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import ActiveTimer, Attachment, ChecklistItem, JiraProjectLink, Project, Task, TaskComment, TaskDependency, TaskLabel
from app.schemas import ProjectBulkDeleteInput, ProjectInput

from app.trash_service import preserve_project, preserve_task
from app import database as db
from app.serialization import dump

router = APIRouter()

def remove_project_tasks(session,project_id):
    tasks=list(session.scalars(select(Task).where(Task.project_id==project_id)))
    task_ids=[task.id for task in tasks]
    if task_ids and session.scalar(select(ActiveTimer).where(ActiveTimer.task_id.in_(task_ids))):
        raise HTTPException(409,'Pare ou descarte os cronômetros deste projeto antes de remover suas tarefas.')
    for task in tasks:preserve_task(session,task)
    for task in tasks:
        for model in (ChecklistItem,TaskComment,Attachment,TaskLabel):
            for row in session.scalars(select(model).where(model.task_id==task.id)):session.delete(row)
        for row in session.scalars(select(TaskDependency).where((TaskDependency.task_id==task.id)|(TaskDependency.depends_on_id==task.id))):session.delete(row)
        session.delete(task)
    session.flush()
    return len(tasks)

def save_project(data, project_id=None):
    with Session(db.engine) as s:
        row = s.get(Project,project_id) if project_id else Project()
        if row is None: raise HTTPException(404,'Projeto não encontrado')
        status_changed=bool(project_id and row.status!=data.status)
        values=data.model_dump()
        for key in ('start_date','due_date'): values[key]=values[key].isoformat() if values[key] else ''
        for k,v in values.items(): setattr(row,k,v)
        s.add(row); s.commit(); s.refresh(row)
        result=dump(row)
    if status_changed:
        # A project created from an epic sends its new status to Jira when that is turned on.
        from app.jira_service import auto_project_status
        auto_project_status(project_id)
    return result

@router.post('/api/projects',status_code=201)
def create_project(data: ProjectInput): return save_project(data)

@router.put('/api/projects/{project_id}')
def update_project(project_id:int,data:ProjectInput): return save_project(data,project_id)

@router.delete('/api/projects/{project_id}')
def delete_project(project_id:int):
    with Session(db.engine) as s:
        row=s.get(Project,project_id)
        if not row: raise HTTPException(404,'Projeto não encontrado')
        if s.scalar(select(Task).where(Task.project_id==project_id)): raise HTTPException(409,'Remova ou transfira as tarefas deste projeto primeiro.')
        preserve_project(s,row)
        s.delete(row); s.commit()
        return {'ok':True}

@router.delete('/api/projects/{project_id}/tasks')
def delete_project_tasks(project_id:int):
    with Session(db.engine) as s:
        if not s.get(Project,project_id):raise HTTPException(404,'Projeto não encontrado')
        removed=remove_project_tasks(s,project_id);s.commit()
        return {'ok':True,'tasks_removed':removed}

def trash_project_with_tasks(session,row):
    """Move a project and its tasks to the trash and drop its Jira import links. Caller commits."""
    removed=remove_project_tasks(session,row.id);preserve_project(session,row)
    for link in session.scalars(select(JiraProjectLink).where(JiraProjectLink.project_id==row.id)):session.delete(link)
    session.delete(row)
    return removed

@router.delete('/api/projects/{project_id}/with-tasks')
def delete_project_with_tasks(project_id:int):
    with Session(db.engine) as s:
        row=s.get(Project,project_id)
        if not row:raise HTTPException(404,'Projeto não encontrado')
        removed=trash_project_with_tasks(s,row);s.commit()
        return {'ok':True,'tasks_removed':removed,'project_removed':True}

@router.post('/api/projects/bulk-delete')
def delete_projects_with_tasks(data:ProjectBulkDeleteInput):
    """Several projects (and their tasks) go to the trash in one transaction: all of them or none."""
    with Session(db.engine) as s:
        rows=list(s.scalars(select(Project).where(Project.id.in_(data.ids))))
        missing=set(data.ids)-{row.id for row in rows}
        if missing:raise HTTPException(404,'Alguns projetos não foram encontrados. Atualize a página e tente de novo.')
        running=s.scalars(select(Project.name).join(Task,Task.project_id==Project.id).join(ActiveTimer,ActiveTimer.task_id==Task.id).where(Project.id.in_(data.ids)).distinct()).all()
        if running:raise HTTPException(409,'Pare ou descarte os cronômetros antes de excluir: '+', '.join(sorted(running))+'.')
        removed=sum(trash_project_with_tasks(s,row) for row in rows)
        s.commit()
        return {'ok':True,'projects_removed':len(rows),'tasks_removed':removed}
@router.post('/api/projects/{project_id}/archive')
def archive_project(project_id:int):
    with Session(db.engine) as s:
        row=s.get(Project,project_id)
        if not row: raise HTTPException(404,'Projeto não encontrado')
        task_ids=list(s.scalars(select(Task.id).where(Task.project_id==project_id)))
        if task_ids and s.scalar(select(ActiveTimer).where(ActiveTimer.task_id.in_(task_ids))):
            raise HTTPException(409,'Pare ou descarte os cronômetros deste projeto antes de arquivá-lo.')
        row.is_archived=True; s.commit()
        return {'ok':True}
@router.post('/api/projects/{project_id}/restore')
def restore_project(project_id:int):
    with Session(db.engine) as s:
        row=s.get(Project,project_id)
        if not row: raise HTTPException(404,'Projeto não encontrado')
        row.is_archived=False; s.commit()
        return {'ok':True}

