"""SQLAlchemy persistence models for Project Board."""

from sqlalchemy import Index, event, select, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class AutomaticBackupSettings(Base):
    __tablename__ = 'automatic_backup_settings'
    id: Mapped[int] = mapped_column(primary_key=True)
    enabled: Mapped[bool] = mapped_column(default=False)
    interval_hours: Mapped[int] = mapped_column(default=24)
    retention: Mapped[int] = mapped_column(default=7)
    directory: Mapped[str] = mapped_column(default='')
    last_backup_at: Mapped[str] = mapped_column(default='')
    last_file: Mapped[str] = mapped_column(default='')
    last_error: Mapped[str] = mapped_column(default='')


class InterfacePreferences(Base):
    __tablename__ = 'interface_preferences'
    id: Mapped[int] = mapped_column(primary_key=True)
    content: Mapped[str] = mapped_column(default='{}')


class TrashItem(Base):
    __tablename__ = 'trash_items'
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str]
    original_id: Mapped[int]
    title: Mapped[str]
    deleted_at: Mapped[str]
    snapshot: Mapped[str]


class Project(Base):
    __tablename__ = 'projects'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    description: Mapped[str] = mapped_column(default='')
    is_archived: Mapped[bool] = mapped_column(default=False)
    status: Mapped[str] = mapped_column(default='active', server_default='active')  # planned | active | waiting | done
    priority: Mapped[str] = mapped_column(default='medium', server_default='medium')
    start_date: Mapped[str] = mapped_column(default='', server_default='')
    due_date: Mapped[str] = mapped_column(default='', server_default='')


class Task(Base):
    __tablename__ = 'tasks'
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    project_id: Mapped[int]
    status: Mapped[str]
    priority: Mapped[str]
    assignee: Mapped[str]
    due_date: Mapped[str]
    estimated_hours: Mapped[float]
    is_archived: Mapped[bool] = mapped_column(default=False)
    recurrence: Mapped[str] = mapped_column(default='none')
    recurrence_end: Mapped[str] = mapped_column(default='')
    # UTC timestamp of the moment the task reached "done"; empty while open.
    completed_at: Mapped[str] = mapped_column(default='', server_default='')
    # Manual order of the cards inside a Kanban column (lower first).
    position: Mapped[int | None] = mapped_column(nullable=True)


class ChecklistItem(Base):
    __tablename__ = 'checklist_items'
    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int]
    title: Mapped[str]
    is_done: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[str]


class TaskComment(Base):
    __tablename__ = 'task_comments'
    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int]
    author: Mapped[str]
    content: Mapped[str]
    created_at: Mapped[str]


class Label(Base):
    __tablename__ = 'labels'
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    color: Mapped[str]


class TaskLabel(Base):
    __tablename__ = 'task_labels'
    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int]
    label_id: Mapped[int]


class TaskDependency(Base):
    __tablename__ = 'task_dependencies'
    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int]
    depends_on_id: Mapped[int]


class Attachment(Base):
    __tablename__ = 'attachments'
    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int]
    original_name: Mapped[str]
    stored_name: Mapped[str]
    size: Mapped[int]
    created_at: Mapped[str]


class Entry(Base):
    __tablename__ = 'entries'
    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int]
    task_title: Mapped[str]
    hours: Mapped[float]
    note: Mapped[str]
    created_at: Mapped[str]
    # Local calendar day the hours belong to (used by reports and daily review).
    work_date: Mapped[str] = mapped_column(default='', server_default='')
    # Real session boundaries when the entry comes from the timer (UTC).
    started_at: Mapped[str | None] = mapped_column(nullable=True)
    finished_at: Mapped[str | None] = mapped_column(nullable=True)


class History(Base):
    __tablename__ = 'history'
    id: Mapped[int] = mapped_column(primary_key=True)
    task_title: Mapped[str]
    old_status: Mapped[str]
    new_status: Mapped[str]
    created_at: Mapped[str]


class Profile(Base):
    __tablename__ = 'profile'
    id: Mapped[int] = mapped_column(primary_key=True)
    display_name: Mapped[str]


class WorkspaceSettings(Base):
    __tablename__ = 'workspace_settings'
    id: Mapped[int] = mapped_column(primary_key=True)
    board_name: Mapped[str]
    theme: Mapped[str]
    appearance: Mapped[str] = mapped_column(default='light')
    notifications_enabled: Mapped[bool] = mapped_column(default=True)
    wip_limit: Mapped[int] = mapped_column(default=0, server_default='0')  # max tasks in "Fazendo"; 0 = no limit
    timer_reminder_hours: Mapped[int] = mapped_column(default=3, server_default='3')  # warn about running timers; 0 = off


class ActiveTimer(Base):
    __tablename__ = 'active_timer'
    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int]
    started_at: Mapped[str]
    elapsed_seconds: Mapped[float] = mapped_column(default=0)
    paused_at: Mapped[str | None] = mapped_column(nullable=True)
    # First start of the session; started_at is reset on every resume.
    session_started_at: Mapped[str] = mapped_column(default='', server_default='')


task_label_index = Index('uq_task_label', TaskLabel.task_id, TaskLabel.label_id, unique=True)
task_dependency_index = Index('uq_task_dependency', TaskDependency.task_id, TaskDependency.depends_on_id, unique=True)
timer_task_index = Index('uq_active_timer_task_id', ActiveTimer.task_id, unique=True)


def allocate_identifier(mapper, connection, target):
    if target.id is not None:
        return
    kind = 'task' if isinstance(target, Task) else 'project'
    highest = connection.scalar(select(func.max(target.__table__.c.id))) or 0
    reserved = connection.scalar(select(func.max(TrashItem.original_id)).where(TrashItem.kind == kind)) or 0
    if kind == 'task':
        highest = max(highest, connection.scalar(select(func.max(Entry.task_id))) or 0, connection.scalar(select(func.max(TaskActivity.task_id))) or 0)
    allocated = connection.info.setdefault('board_allocated_ids', {})
    target.id = max(highest, reserved, allocated.get(kind, 0)) + 1
    allocated[kind] = target.id


event.listen(Task, 'before_insert', allocate_identifier)
event.listen(Project, 'before_insert', allocate_identifier)


def stamp_completion(target):
    """Keep completed_at consistent with the status, whatever changed it."""
    from sqlalchemy import inspect
    session = inspect(target).session
    if session and session.info.get('skip_task_history'):
        return  # backup restore: keep the stored values exactly as they were
    if target.status == 'done':
        if not target.completed_at:
            from datetime import datetime, timezone
            target.completed_at = datetime.now(timezone.utc).isoformat()
    elif target.completed_at:
        target.completed_at = ''


@event.listens_for(Task, 'before_insert')
def task_before_insert(mapper, connection, target):
    stamp_completion(target)
    if target.position is None:
        # New cards go to the end, as they did with the old local ordering.
        allocated = connection.info.setdefault('board_allocated_ids', {})
        highest = connection.scalar(select(func.max(Task.__table__.c.position))) or 0
        target.position = max(highest, allocated.get('position', 0)) + 1
        allocated['position'] = target.position


@event.listens_for(Task, 'before_update')
def task_before_update(mapper, connection, target):
    stamp_completion(target)


class TaskActivity(Base):
    __tablename__ = 'task_activity'
    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(index=True)
    task_title: Mapped[str]
    actor: Mapped[str]
    action: Mapped[str]
    changes: Mapped[str]
    created_at: Mapped[str]

from app.task_history import register_history
register_history()


class JiraLink(Base):
    __tablename__ = 'jira_links'
    task_id: Mapped[int] = mapped_column(primary_key=True)
    site: Mapped[str]
    issue_key: Mapped[str]
    summary: Mapped[str]
    origin: Mapped[str] = mapped_column(default='linked')
    project_key: Mapped[str] = mapped_column(default='')
    snapshot: Mapped[str] = mapped_column(default='{}')
    last_status: Mapped[str] = mapped_column(default='')
    status_error: Mapped[str] = mapped_column(default='')

class JiraWorklog(Base):
    __tablename__ = 'jira_worklogs'
    entry_id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int]
    site: Mapped[str]
    issue_key: Mapped[str]
    state: Mapped[str]
    worklog_id: Mapped[str] = mapped_column(default='')
    error: Mapped[str] = mapped_column(default='')
    attempted_at: Mapped[str]
    reference: Mapped[str] = mapped_column(default='')
    requested_seconds: Mapped[int] = mapped_column(default=0)
    requested_started: Mapped[str] = mapped_column(default='')
    note_hash: Mapped[str] = mapped_column(default='')
    checked_at: Mapped[str] = mapped_column(default='')

@event.listens_for(Entry,'before_insert')
def allocate_entry_id(mapper,connection,target):
    if target.id is None:
        reserved=connection.scalar(select(func.max(JiraWorklog.entry_id))) or 0
        current=connection.scalar(select(func.max(Entry.id))) or 0
        allocated=connection.info.setdefault('board_allocated_ids',{})
        target.id=max(reserved,current,allocated.get('entry',0))+1
        allocated['entry']=target.id


class JiraProjectLink(Base):
    __tablename__='jira_project_links'
    id:Mapped[int]=mapped_column(primary_key=True)
    site:Mapped[str]
    project_key:Mapped[str]
    project_id:Mapped[int]
    epic_key:Mapped[str]=mapped_column(default='')

class JiraPreferences(Base):
    __tablename__='jira_preferences'
    id:Mapped[int]=mapped_column(primary_key=True)
    content:Mapped[str]=mapped_column(default='{}')

class JiraLog(Base):
    __tablename__='jira_logs'
    id:Mapped[int]=mapped_column(primary_key=True)
    operation:Mapped[str]
    status:Mapped[str]
    message:Mapped[str]
    created_at:Mapped[str]

class SyncJob(Base):
    __tablename__='sync_jobs'
    id:Mapped[str]=mapped_column(primary_key=True)
    content:Mapped[str]
