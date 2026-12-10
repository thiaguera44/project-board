"""Time entries API routes."""
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models import JiraWorklog, ActiveTimer, Entry, Project, Task
from app.schemas import EntryInput, TimerInput

from app import database as db
from app.serialization import dump
from app.time_utils import local_date, local_today

router = APIRouter()

def save_entry(data:EntryInput, entry_id=None):
    with Session(db.engine) as s:
        task=s.get(Task,data.task_id)
        if not task: raise HTTPException(404,'Tarefa não encontrada')
        row=s.get(Entry,entry_id) if entry_id else Entry(created_at=datetime.now(timezone.utc).isoformat())
        if row is None: raise HTTPException(404,'Registro de horas não encontrado')
        if entry_id and (log:=s.get(JiraWorklog,entry_id)) and log.state!='failed':
            raise HTTPException(409,'Este registro já foi enviado ou tem envio pendente de confirmação no Jira. Confira o Jira antes de alterar.')
        row.task_id=data.task_id
        row.task_title=task.title
        row.hours=data.hours
        row.note=data.note
        if data.work_date:
            row.created_at=datetime.combine(data.work_date,datetime.min.time(),tzinfo=timezone.utc).replace(hour=12).isoformat()
            row.work_date=data.work_date.isoformat()
        elif not row.work_date:
            row.work_date=local_today()
        s.add(row); s.commit(); s.refresh(row)
        return dump(row)

@router.post('/api/entries',status_code=201)
def create_entry(data:EntryInput): return save_entry(data)

@router.put('/api/entries/{entry_id}')
def update_entry(entry_id:int,data:EntryInput): return save_entry(data,entry_id)

@router.delete('/api/entries/{entry_id}')
def delete_entry(entry_id:int):
    with Session(db.engine) as s:
        row=s.get(Entry,entry_id)
        if not row: raise HTTPException(404,'Registro de horas não encontrado')
        s.delete(row); s.commit()
        return {'ok':True}
@router.get('/api/timers')
def list_timers():
    with Session(db.engine) as s:
        rows = s.execute(select(ActiveTimer, Task.title, Project.name).outerjoin(
            Task, Task.id == ActiveTimer.task_id
        ).outerjoin(Project, Project.id == Task.project_id).order_by(ActiveTimer.id))
        return [{**dump(timer), 'task_title': title or 'Tarefa', 'project_name': project or ''}
                for timer, title, project in rows]

@router.post('/api/timer/start',status_code=201)
def start_timer(data: TimerInput):
    with Session(db.engine) as s:
        task=s.get(Task,data.task_id)
        project=s.get(Project,task.project_id) if task else None
        if not task or task.is_archived or not project or project.is_archived: raise HTTPException(404,'Tarefa não encontrada')
        if s.scalar(select(ActiveTimer).where(ActiveTimer.task_id==data.task_id)):
            raise HTTPException(409,'Esta tarefa já tem um cronômetro em andamento.')
        now=datetime.now(timezone.utc).isoformat()
        timer=ActiveTimer(task_id=data.task_id,started_at=now,session_started_at=now,elapsed_seconds=0,paused_at=None)
        s.add(timer)
        try: s.commit()
        except IntegrityError:
            s.rollback()
            raise HTTPException(409,'Esta tarefa já tem um cronômetro em andamento.')
        s.refresh(timer)
        return dump(timer)

def timer_elapsed_seconds(timer: ActiveTimer, now: datetime) -> float:
    elapsed = timer.elapsed_seconds
    if timer.paused_at is None:
        elapsed += max(0,(now-datetime.fromisoformat(timer.started_at)).total_seconds())
    return max(0,elapsed)

@router.post('/api/timer/{task_id}/pause')
def pause_timer(task_id:int):
    with Session(db.engine) as s:
        timer=s.scalar(select(ActiveTimer).where(ActiveTimer.task_id==task_id))
        if not timer: raise HTTPException(404,'Nenhum cronômetro nesta tarefa')
        if timer.paused_at is not None: raise HTTPException(409,'Este cronômetro já está pausado')
        now=datetime.now(timezone.utc)
        timer.elapsed_seconds=timer_elapsed_seconds(timer,now)
        timer.paused_at=now.isoformat()
        s.commit(); s.refresh(timer)
        return dump(timer)

@router.post('/api/timer/{task_id}/resume')
def resume_timer(task_id:int):
    with Session(db.engine) as s:
        timer=s.scalar(select(ActiveTimer).where(ActiveTimer.task_id==task_id))
        if not timer: raise HTTPException(404,'Nenhum cronômetro nesta tarefa')
        if timer.paused_at is None: raise HTTPException(409,'Este cronômetro já está contando')
        timer.started_at=datetime.now(timezone.utc).isoformat()
        timer.paused_at=None
        s.commit(); s.refresh(timer)
        return dump(timer)

def finish_timer(s:Session, timer:ActiveTimer, task:Task, now:datetime|None=None) -> Entry:
    """Turn a running or paused timer into an hours entry, inside the caller's transaction."""
    now=now or datetime.now(timezone.utc)
    elapsed=timer_elapsed_seconds(timer,now)
    minutes=max(1,int((elapsed+30)//60))
    session_start=timer.session_started_at or timer.started_at
    entry=Entry(task_id=task.id,task_title=task.title,hours=minutes/60,note='Cronômetro',created_at=now.isoformat(),
        work_date=local_date(session_start),started_at=session_start,finished_at=now.isoformat())
    s.add(entry); s.delete(timer)
    return entry

@router.post('/api/timer/{task_id}/stop')
def stop_timer(task_id:int):
    with Session(db.engine) as s:
        timer=s.scalar(select(ActiveTimer).where(ActiveTimer.task_id==task_id))
        if not timer: raise HTTPException(404,'Nenhum cronômetro em andamento nesta tarefa')
        task=s.get(Task,task_id)
        if not task: raise HTTPException(404,'Tarefa não encontrada')
        entry=finish_timer(s,timer,task)
        s.commit(); s.refresh(entry);entry_id=entry.id
    from app.jira_service import auto_hours
    auto_hours(entry_id)
    with Session(db.engine) as s: return dump(s.get(Entry,entry_id))

@router.delete('/api/timer/{task_id}')
def discard_timer(task_id:int):
    with Session(db.engine) as s:
        timer=s.scalar(select(ActiveTimer).where(ActiveTimer.task_id==task_id))
        if not timer: raise HTTPException(404,'Nenhum cronômetro em andamento nesta tarefa')
        s.delete(timer); s.commit()
        return {'ok':True}

