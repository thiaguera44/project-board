"""Projects API routes."""
from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import ActiveTimer, Project, Task
from app.schemas import ProjectInput

from app.trash_service import preserve_project
from app import database as db
from app.serialization import dump

router = APIRouter()

def save_project(data, project_id=None):
    with Session(db.engine) as s:
        row = s.get(Project,project_id) if project_id else Project()
        if row is None: raise HTTPException(404,'Projeto não encontrado')
        for k,v in data.model_dump().items(): setattr(row,k,v)
        s.add(row); s.commit(); s.refresh(row)
        return dump(row)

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

