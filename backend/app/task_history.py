"""Transactional task audit shared by manual editing and integrations."""
import json
from datetime import datetime, timezone
from sqlalchemy import event, inspect, select

FIELDS = ('title', 'project_id', 'status', 'priority', 'assignee', 'due_date',
          'estimated_hours', 'is_archived', 'recurrence', 'recurrence_end',
          'runrunit_id', 'runrunit_board_id', 'runrunit_task_title', 'runrunit_board_name')


def record(connection, target, action, changes):
    from app.models import Profile, TaskActivity
    session = inspect(target).session
    if session and session.info.get('skip_task_history'):
        return
    actor = connection.scalar(select(Profile.display_name).where(Profile.id == 1)) or 'Perfil local'
    connection.execute(TaskActivity.__table__.insert().values(
        task_id=target.id, task_title=target.title, actor=actor, action=action,
        changes=json.dumps(changes, ensure_ascii=False),
        created_at=datetime.now(timezone.utc).isoformat()))


def inserted(mapper, connection, target):
    record(connection, target, 'created', [])


def updated(mapper, connection, target):
    # Attribute history retains the original values after the UPDATE.
    changes = []
    state = inspect(target)
    for field in FIELDS:
        history = state.attrs[field].history
        if history.has_changes() and history.deleted:
            old, new = history.deleted[0], getattr(target, field)
            if old != new:
                changes.append({'field': field, 'old': old, 'new': new})
    if changes:
        record(connection, target, 'updated', changes)


def deleted(mapper, connection, target):
    record(connection, target, 'deleted', [])


def register_history():
    from app.models import Task
    event.listen(Task, 'after_insert', inserted)
    event.listen(Task, 'after_update', updated)
    event.listen(Task, 'after_delete', deleted)


def record_links(session, task, field, old, new):
    if old != new:
        record(session.connection(), task, 'updated', [{'field': field, 'old': old, 'new': new}])
