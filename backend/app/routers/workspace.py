"""Workspace API routes."""
import json
from datetime import datetime, timezone
from fastapi import APIRouter
from app.models import InterfacePreferences, JiraLink, JiraWorklog, TaskActivity
from app.schemas import InterfacePreferencesInput
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import ActiveTimer, Attachment, ChecklistItem, Entry, History, Label, Profile, Project, Task, TaskComment, TaskDependency, TaskLabel, WorkspaceSettings
from app.schemas import ProfileInput, SettingsInput

from app import database as db
from app.serialization import dump

router = APIRouter()


@router.get('/api/preferences')
def get_preferences():
    with Session(db.engine) as session:
        row = session.get(InterfacePreferences, 1)
        return InterfacePreferencesInput.model_validate_json(row.content) if row else InterfacePreferencesInput()


@router.put('/api/preferences')
def update_preferences(data: InterfacePreferencesInput):
    with Session(db.engine) as session:
        row = session.get(InterfacePreferences, 1) or InterfacePreferences(id=1)
        row.content = data.model_dump_json()
        session.add(row)
        session.commit()
        return data

def movements(s):
    """Status moves for the History page, from the task audit plus legacy rows.

    The `history` table was the original status log. Since the task audit
    (task_activity) also records every status change, new moves are read from it;
    legacy rows written alongside an audit record are skipped to avoid duplicates.
    """
    audit=[]
    for row in s.scalars(select(TaskActivity).where(TaskActivity.action=='updated',TaskActivity.changes.contains('"status"')).order_by(TaskActivity.id)):
        try: changes=json.loads(row.changes)
        except ValueError: continue
        for change in changes:
            if change.get('field')=='status':
                audit.append({'id':-row.id,'task_title':row.task_title,'old_status':change.get('old') or '','new_status':change.get('new') or '','created_at':row.created_at})
    def moment(value):
        try:
            parsed=datetime.fromisoformat(value)
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        except (TypeError,ValueError): return None
    recorded={}
    for item in audit: recorded.setdefault((item['old_status'],item['new_status']),[]).append(moment(item['created_at']))
    legacy=[]
    for row in s.scalars(select(History).order_by(History.id)):
        when=moment(row.created_at)
        twins=recorded.get((row.old_status,row.new_status),[])
        if when and any(other and abs((other-when).total_seconds())<=5 for other in twins): continue
        legacy.append(dump(row))
    return sorted(legacy+audit,key=lambda item:(item['created_at'],item['id']))

@router.get('/api/board')
def board():
    with Session(db.engine) as s:
        projects = list(s.scalars(select(Project).order_by(Project.id)))
        tasks = list(s.scalars(select(Task).order_by(Task.position,Task.id)))
        active_project_ids = {row.id for row in projects if not row.is_archived}
        # Group links once (dict lookups) instead of scanning every link for every task.
        labels_by_task:dict[int,list[int]] = {}
        for item in s.scalars(select(TaskLabel).order_by(TaskLabel.id)): labels_by_task.setdefault(item.task_id,[]).append(item.label_id)
        dependencies_by_task:dict[int,list[int]] = {}
        for item in s.scalars(select(TaskDependency).order_by(TaskDependency.id)): dependencies_by_task.setdefault(item.task_id,[]).append(item.depends_on_id)
        jira_links={link.task_id:dump(link) for link in s.scalars(select(JiraLink))}
        jira_records={row.entry_id:row.state for row in s.scalars(select(JiraWorklog))}
        def task_dump(row):
            return {**dump(row), 'jira':jira_links.get(row.id), 'label_ids': labels_by_task.get(row.id,[]), 'dependency_ids': dependencies_by_task.get(row.id,[])}
        result = {
            'projects': [dump(row) for row in projects if not row.is_archived],
            'tasks': [task_dump(row) for row in tasks if not row.is_archived and row.project_id in active_project_ids],
            'archived_projects': [dump(row) for row in projects if row.is_archived],
            'archived_tasks': [task_dump(row) for row in tasks if row.is_archived and row.project_id in active_project_ids],
            'checklist_items': [dump(row) for row in s.scalars(select(ChecklistItem).order_by(ChecklistItem.id))],
            'comments': [dump(row) for row in s.scalars(select(TaskComment).order_by(TaskComment.id))],
            'attachments': [dump(row) for row in s.scalars(select(Attachment).order_by(Attachment.id))],
            'labels': [dump(row) for row in s.scalars(select(Label).order_by(Label.name))],
            'entries': [{**dump(row),'jira_state':jira_records.get(row.id,'pending')} for row in s.scalars(select(Entry).order_by(Entry.id))],
            'history': movements(s),
        }
        result['active_timers'] = [dump(timer) for timer in s.scalars(select(ActiveTimer).order_by(ActiveTimer.id))]
        return result

@router.get('/api/profile')
def get_profile():
    with Session(db.engine) as s:
        row = s.get(Profile, 1)
        return {'display_name': row.display_name if row else ''}

@router.put('/api/profile')
def update_profile(data: ProfileInput):
    with Session(db.engine) as s:
        row = s.get(Profile, 1) or Profile(id=1)
        row.display_name = data.display_name.strip()
        s.add(row); s.commit()
        return {'display_name': row.display_name}

@router.get('/api/settings')
def get_settings():
    with Session(db.engine) as s:
        row = s.get(WorkspaceSettings, 1)
        return {
            'board_name': row.board_name if row else 'project-board',
            'theme': row.theme if row else 'azul',
            'appearance': row.appearance if row else 'light',
            'notifications_enabled': row.notifications_enabled if row else True,
            'wip_limit': row.wip_limit if row else 0,
            'timer_reminder_hours': row.timer_reminder_hours if row else 3,
        }

@router.put('/api/settings')
def update_settings(data: SettingsInput):
    with Session(db.engine) as s:
        row = s.get(WorkspaceSettings, 1) or WorkspaceSettings(id=1)
        row.board_name = data.board_name.strip()
        row.theme = data.theme
        row.appearance = data.appearance
        row.notifications_enabled = data.notifications_enabled
        row.wip_limit = data.wip_limit
        row.timer_reminder_hours = data.timer_reminder_hours
        s.add(row); s.commit()
        return dump(row)
