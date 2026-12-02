"""Backup API routes."""
from datetime import datetime, timezone
import base64
import json
from app.models import TrashItem, TaskActivity, JiraLink, JiraWorklog, JiraProjectLink, JiraPreferences, JiraLog
import binascii
from pathlib import Path
from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.task_rules import graph_has_cycle
from app.backup_files import prepared_attachments, synchronized_storage
from app.models import ActiveTimer, Attachment, ChecklistItem, Entry, History, Label, Profile, Project, Task, TaskComment, TaskDependency, TaskLabel, WorkspaceSettings
from app.schemas import BackupPayload

from app import database as db
from app.serialization import dump
from ..branding import APP_NAME

router = APIRouter()

@router.get('/api/backup')
@synchronized_storage
def export_backup():
    with Session(db.engine) as s:
        # Keep all database reads in one SQLite snapshot.
        s.connection().exec_driver_sql('BEGIN')
        profile = s.get(Profile, 1)
        settings = s.get(WorkspaceSettings, 1)
        attachment_rows = list(s.scalars(select(Attachment).order_by(Attachment.id)))
        attachment_backup = []
        for row in attachment_rows:
            path = db.attachments_dir / row.stored_name
            attachment_backup.append({**dump(row), 'content_base64': base64.b64encode(path.read_bytes()).decode('ascii') if path.is_file() else ''})
        trash_backup=[]
        for item in s.scalars(select(TrashItem).order_by(TrashItem.id)):
            snapshot=json.loads(item.snapshot)
            for attachment in snapshot.get('attachments',[]):
                path=db.attachments_dir/attachment['stored_name']
                attachment['content_base64']=base64.b64encode(path.read_bytes()).decode('ascii') if path.is_file() else ''
            trash_backup.append({**dump(item),'snapshot':snapshot})
        return {
            'jira_links':[dump(row) for row in s.scalars(select(JiraLink))],
            'jira_worklogs':[dump(row) for row in s.scalars(select(JiraWorklog))],
            'jira_projects':[dump(row) for row in s.scalars(select(JiraProjectLink))],
            'jira_preferences':[dump(row) for row in s.scalars(select(JiraPreferences))],
            'jira_logs':[dump(row) for row in s.scalars(select(JiraLog))],
            'trash_items':trash_backup,
            'task_activity':[dump(row) for row in s.scalars(select(TaskActivity).order_by(TaskActivity.id))],
            'format_version': 1,
            'exported_at': datetime.now(timezone.utc).isoformat(),
            'profile': {'display_name': profile.display_name} if profile else None,
            'settings': {
                'board_name': APP_NAME,
                'theme': settings.theme if settings else 'azul',
                'appearance': settings.appearance if settings else 'light',
                'notifications_enabled': settings.notifications_enabled if settings else True,
                'wip_limit': settings.wip_limit if settings else 0,
                'timer_reminder_hours': settings.timer_reminder_hours if settings else 3,
            },
            'projects': [dump(row) for row in s.scalars(select(Project).order_by(Project.id))],
            'tasks': [dump(row) for row in s.scalars(select(Task).order_by(Task.id))],
            'checklist_items': [dump(row) for row in s.scalars(select(ChecklistItem).order_by(ChecklistItem.id))],
            'comments': [dump(row) for row in s.scalars(select(TaskComment).order_by(TaskComment.id))],
            'attachments': attachment_backup,
            'labels': [dump(row) for row in s.scalars(select(Label).order_by(Label.id))],
            'task_labels': [dump(row) for row in s.scalars(select(TaskLabel).order_by(TaskLabel.id))],
            'task_dependencies': [dump(row) for row in s.scalars(select(TaskDependency).order_by(TaskDependency.id))],
            'entries': [dump(row) for row in s.scalars(select(Entry).order_by(Entry.id))],
            'history': [dump(row) for row in s.scalars(select(History).order_by(History.id))],
            'active_timers': [dump(row) for row in s.scalars(select(ActiveTimer).order_by(ActiveTimer.id))],
        }

@router.post('/api/backup/restore')
@synchronized_storage
def restore_backup(data: BackupPayload):
    from app.sync_jobs import active
    if active():raise HTTPException(409,'Aguarde as sincronizações antes de restaurar um backup.')
    def unique_ids(rows, label):
        ids = [row.id for row in rows]
        if len(ids) != len(set(ids)):
            raise HTTPException(422, f'O backup contém identificadores duplicados em {label}.')
    unique_ids(data.projects, 'projetos'); unique_ids(data.tasks, 'tarefas')
    unique_ids(data.checklist_items, 'checklist'); unique_ids(data.comments, 'comentários'); unique_ids(data.attachments, 'anexos'); unique_ids(data.labels, 'etiquetas'); unique_ids(data.task_labels, 'vínculos de etiquetas'); unique_ids(data.task_dependencies, 'dependências')
    unique_ids(data.entries, 'horas'); unique_ids(data.history, 'histórico'); unique_ids(data.active_timers, 'cronômetros')
    unique_ids(data.jira_projects,'projetos Jira');unique_ids(data.jira_logs,'histórico Jira')
    if len({(row.site,row.project_key,row.epic_key) for row in data.jira_projects})!=len(data.jira_projects):raise HTTPException(422,'Projetos Jira duplicados no backup.')
    if len({row.task_id for row in data.jira_links})!=len(data.jira_links) or len({row.entry_id for row in data.jira_worklogs})!=len(data.jira_worklogs):
        raise HTTPException(422,'Vínculos ou envios Jira duplicados no backup.')
    unique_ids(data.trash_items, 'lixeira')
    unique_ids(data.task_activity, 'histórico de tarefas')
    if len({(row.kind,row.original_id) for row in data.trash_items})!=len(data.trash_items):
        raise HTTPException(422,'O backup contém itens repetidos na lixeira.')
    for row in data.trash_items:
        active=data.tasks if row.kind=='task' else data.projects
        if any(item.id==row.original_id for item in active):
            raise HTTPException(422,'Um identificador está no quadro e na lixeira ao mesmo tempo.')
    project_ids = {row.id for row in data.projects}
    task_ids = {row.id for row in data.tasks}
    if any(row.project_id not in project_ids for row in data.tasks):
        raise HTTPException(422, 'O backup contém tarefas ligadas a projetos inexistentes.')
    if any(row.task_id not in task_ids for row in data.checklist_items):
        raise HTTPException(422, 'O backup contém itens de checklist ligados a tarefas inexistentes.')
    if any(row.task_id not in task_ids for row in data.comments):
        raise HTTPException(422, 'O backup contém comentários ligados a tarefas inexistentes.')
    if any(row.task_id not in task_ids for row in data.attachments):
        raise HTTPException(422, 'O backup contém anexos ligados a tarefas inexistentes.')
    attachment_contents = {}
    all_attachments=list(data.attachments)+[attachment for item in data.trash_items for attachment in item.snapshot.attachments]
    for row in all_attachments:
        if row.stored_name != Path(row.stored_name).name or row.stored_name in attachment_contents: raise HTTPException(422, 'O backup contém nomes de anexos inválidos.')
        try: content = base64.b64decode(row.content_base64, validate=True)
        except (ValueError, binascii.Error): raise HTTPException(422, 'O backup contém um anexo inválido.')
        if len(content) != row.size or len(content) > 20*1024*1024: raise HTTPException(422, 'O tamanho de um anexo do backup é inválido.')
        attachment_contents[row.stored_name] = content
    label_ids = {row.id for row in data.labels}
    if any(row.task_id not in task_ids or row.label_id not in label_ids for row in data.task_labels):
        raise HTTPException(422, 'O backup contém vínculos de etiquetas inválidos.')
    if len({(row.task_id,row.label_id) for row in data.task_labels}) != len(data.task_labels):
        raise HTTPException(422, 'O backup contém etiquetas duplicadas na mesma tarefa.')
    if any(row.task_id not in task_ids or row.depends_on_id not in task_ids or row.task_id==row.depends_on_id for row in data.task_dependencies):
        raise HTTPException(422, 'O backup contém dependências de tarefas inválidas.')
    if len({(row.task_id,row.depends_on_id) for row in data.task_dependencies}) != len(data.task_dependencies):
        raise HTTPException(422, 'O backup contém dependências duplicadas.')
    dependency_graph:dict[int,list[int]]={}
    for row in data.task_dependencies: dependency_graph.setdefault(row.task_id,[]).append(row.depends_on_id)
    if graph_has_cycle(dependency_graph):
        raise HTTPException(422, 'O backup contém um ciclo entre dependências de tarefas.')
    if any(row.task_id not in task_ids for row in data.active_timers):
        raise HTTPException(422, 'O backup contém cronômetros ligados a tarefas inexistentes.')
    archived_project_ids = {row.id for row in data.projects if row.is_archived}
    archived_task_ids = {row.id for row in data.tasks if row.is_archived or row.project_id in archived_project_ids}
    if any(row.task_id in archived_task_ids for row in data.active_timers):
        raise HTTPException(422, 'O backup contém cronômetros em tarefas arquivadas.')
    if len({row.task_id for row in data.active_timers}) != len(data.active_timers):
        raise HTTPException(422, 'O backup contém mais de um cronômetro para a mesma tarefa.')
    with prepared_attachments(db.attachments_dir, attachment_contents):
        with Session(db.engine) as s:
            try:
                s.info['skip_task_history']=True
                for model in (JiraProjectLink, JiraPreferences, JiraLog, JiraLink, TaskActivity, TrashItem, ActiveTimer, Attachment, TaskDependency, TaskLabel, TaskComment, ChecklistItem, Label, Entry, History, Task, Project, Profile, WorkspaceSettings):
                    for row in s.scalars(select(model)):
                        s.delete(row)
                    s.flush()
                s.flush()
                s.add_all(Project(**row.model_dump()) for row in data.projects)
                s.flush()
                s.add_all(Task(**row.model_dump()) for row in data.tasks)
                s.flush()
                s.add_all(ChecklistItem(**row.model_dump()) for row in data.checklist_items)
                s.add_all(TaskComment(**row.model_dump()) for row in data.comments)
                s.add_all(Attachment(**row.model_dump(exclude={'content_base64'})) for row in data.attachments)
                s.add_all(Label(**row.model_dump()) for row in data.labels)
                s.flush()
                s.add_all(TaskLabel(**row.model_dump()) for row in data.task_labels)
                s.add_all(TaskDependency(**row.model_dump()) for row in data.task_dependencies)
                s.add_all(Entry(**row.model_dump()) for row in data.entries)
                s.add_all(History(**row.model_dump()) for row in data.history)
                s.add_all(TaskActivity(**row.model_dump()) for row in data.task_activity)
                s.add_all(JiraLink(**row.model_dump()) for row in data.jira_links)
                s.add_all(JiraProjectLink(**row.model_dump()) for row in data.jira_projects)
                s.add_all(JiraPreferences(**row.model_dump()) for row in data.jira_preferences)
                s.add_all(JiraLog(**row.model_dump()) for row in data.jira_logs)
                for row in data.jira_worklogs:
                    if not s.get(JiraWorklog,row.entry_id): s.add(JiraWorklog(**row.model_dump()))
                s.add_all(ActiveTimer(**row.model_dump()) for row in data.active_timers)
                for item in data.trash_items:
                    snapshot=item.snapshot.model_dump(exclude_none=True)
                    for attachment in snapshot.get('attachments',[]): attachment.pop('content_base64',None)
                    s.add(TrashItem(**item.model_dump(exclude={'snapshot'}),snapshot=json.dumps(snapshot)))
                if data.profile:
                    s.add(Profile(id=1, display_name=data.profile.display_name.strip()))
                s.add(WorkspaceSettings(id=1, **{**data.settings.model_dump(), 'board_name': APP_NAME}))
                s.commit()
            except Exception:
                s.rollback()
                raise
    return {'ok': True, 'projects': len(data.projects), 'tasks': len(data.tasks), 'entries': len(data.entries), 'checklist_items': len(data.checklist_items)}
