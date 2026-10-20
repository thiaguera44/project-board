"""Jira mappings and synchronization shared by routes and timer hooks."""
import json
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import database as db
from app.models import JiraPreferences, JiraLog, JiraLink, Task, Project
from app.jira import JiraError

FIELDS = ('title', 'status', 'due_date', 'estimated_hours', 'assignee', 'priority')

def preferences(site):
    with Session(db.engine) as s:
        row=s.get(JiraPreferences,1)
        return json.loads(row.content).get(site, {}) if row else {}

def save_preferences(site, values):
    with Session(db.engine) as s:
        row=s.get(JiraPreferences,1) or JiraPreferences(id=1,content='{}')
        content=json.loads(row.content);content[site]=values;row.content=json.dumps(content)
        s.add(row);s.commit()
    return values

def record(operation,status,message):
    with Session(db.engine) as s:
        s.add(JiraLog(operation=operation,status=status,message=message,created_at=datetime.now(timezone.utc).isoformat()))
        s.commit()
        for row in list(s.scalars(select(JiraLog).order_by(JiraLog.id.desc())))[100:]:s.delete(row)
        s.commit()

def issue_values(issue, settings):
    fields=issue['fields'];status=fields.get('status') or {};project=fields.get('project') or {}
    key=project.get('key') or issue['key'].rsplit('-',1)[0]
    mapping=settings.get('mappings',{}).get(key,{})
    category=(status.get('statusCategory') or {}).get('key','new')
    local=next((local for local in ('todo','doing','waiting','done') if mapping.get(local)==str(status.get('id'))),None)
    priority=fields.get('priority') or {}
    return dict(title=fields['summary'],status=local or {'new':'todo','indeterminate':'doing','done':'done'}.get(category,'todo'),due_date=fields.get('duedate') or '',estimated_hours=(fields.get('timeoriginalestimate') or 0)/3600,assignee=(fields.get('assignee') or {}).get('displayName') or settings.get('fallback_assignee',''),priority={'1':'critical','2':'high','3':'medium','4':'low','5':'low'}.get(str(priority.get('id')),'medium'))

def sync_status(task_id, automatic=False):
    from app.routers import jira
    with jira.lock:
        try:
            with Session(db.engine) as s:
                task=s.get(Task,task_id);link=s.get(JiraLink,task_id)
                if not task or not link:return False
                site=link.site;key=link.issue_key;project_key=link.project_key or key.rsplit('-',1)[0]
                settings=preferences(site);mapping=settings.get('mappings',{}).get(project_key,{})
                if automatic and not mapping.get('enabled'):return False
                target=mapping.get(task.status)
                if not target:raise HTTPException(409,'Configure o destino deste status na integração Jira.')
                for other in s.scalars(select(JiraLink).where(JiraLink.site==site,JiraLink.issue_key==key,JiraLink.task_id!=task_id)):
                    other_task=s.get(Task,other.task_id)
                    if other_task and not other_task.is_archived and other_task.status!=task.status:
                        raise HTTPException(409,'Tarefas locais vinculadas ao mesmo item têm status diferentes. Resolva a diferença antes de sincronizar.')
            remote=jira.client()
            if remote.site!=site:raise HTTPException(409,'O vínculo pertence a outro site Jira.')
            current=remote.issue(key)['fields'].get('status') or {}
            if str(current.get('id'))!=target:
                transition=next((t for t in remote.transitions(key) if str(t.get('to',{}).get('id'))==target),None)
                if not transition:raise JiraError('O workflow não permite esta transição. Altere o status no Jira ou escolha outro destino.',True)
                if any(f.get('required') and not f.get('hasDefaultValue') for f in transition.get('fields',{}).values()):
                    raise JiraError('Esta transição exige campos adicionais. Conclua-a no Jira.',True)
                remote.transition(key,transition['id'])
            with Session(db.engine) as s:
                link=s.get(JiraLink,task_id);link.last_status=target;link.status_error='';s.commit()
            record('status','success',f'{key}: status sincronizado.');return True
        except (JiraError,HTTPException) as exc:
            message=exc.detail if isinstance(exc,HTTPException) else str(exc)
            with Session(db.engine) as s:
                link=s.get(JiraLink,task_id)
                if link:link.status_error=message;s.commit()
            record('status','error',f'{key}: {message}')
            raise HTTPException(502,message)

def auto_status(task_id):
    with Session(db.engine) as s:
        link=s.get(JiraLink,task_id)
        if not link or not preferences(link.site).get('mappings',{}).get(link.project_key or link.issue_key.rsplit('-',1)[0],{}).get('enabled'):return
    try:
        from app.sync_jobs import start
        start('jira','status',{'task_id':task_id,'automatic':True})
    except HTTPException:pass

def auto_hours(entry_id):
    from app.routers import jira
    from app.models import Entry
    with Session(db.engine) as s:
        entry=s.get(Entry,entry_id);link=s.get(JiraLink,entry.task_id) if entry else None
        if not link or not preferences(link.site).get('auto_sync_hours'):return
    try:
        from app.sync_jobs import start
        start('jira','hours',{'entry_id':entry_id})
    except HTTPException as exc:record('hours','error',f'Registro #{entry_id}: {exc.detail}')
