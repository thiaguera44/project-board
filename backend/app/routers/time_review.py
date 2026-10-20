"""Daily local time review; sends remain explicit integration operations."""
from datetime import date as Date
from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import database as db
from app.models import Entry,Task,Project
from app.serialization import dump
from app.routers.sync_center import overview
router=APIRouter(prefix='/api/time-review')

@router.get('')
def review(date:Date):
    day=date.isoformat();sync=overview()
    by_entry={}
    for row in sync['rows']:
        if row['kind']=='hours':by_entry.setdefault(row['entry_id'],[]).append(row)
    with Session(db.engine) as s:
        tasks={t.id:t for t in s.scalars(select(Task))};projects={p.id:p for p in s.scalars(select(Project))}
        entries=list(s.scalars(select(Entry).where(Entry.created_at.startswith(day)).order_by(Entry.created_at,Entry.id)))
        rows=[]
        for entry in entries:
            task=tasks.get(entry.task_id);project=projects.get(task.project_id) if task else None
            integrations=by_entry.get(entry.id,[])
            rows.append({**dump(entry),'project_name':project.name if project else 'Projeto indisponível','integrations':integrations,'editable':bool(task) and not bool(entry.runrunit_synced_at) and not any(r['provider']=='jira' and r['state'] in ('sent','uncertain') for r in integrations)})
        worked={entry.task_id for entry in entries}
        missing=[{'id':task.id,'title':task.title,'project_name':projects[task.project_id].name} for task in tasks.values() if task.status=='doing' and not task.is_archived and task.id not in worked and task.project_id in projects and not projects[task.project_id].is_archived]
        totals={}
        for row in rows:totals[row['project_name']]=totals.get(row['project_name'],0)+row['hours']
        return {'date':day,'hours':sum(row['hours'] for row in rows),'entries':rows,'projects':[{'name':name,'hours':hours} for name,hours in totals.items()],'without_hours':missing}
