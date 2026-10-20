"""Recoverable deletion snapshots. Hours and history remain independent."""
import json
from datetime import datetime, timezone
from sqlalchemy import select
from app.models import Attachment, ChecklistItem, TaskComment, TaskLabel, TaskDependency, TrashItem
from app.serialization import dump


DETAILS = {'checklist_items': ChecklistItem, 'comments': TaskComment, 'attachments': Attachment, 'task_labels': TaskLabel}


def preserve_task(session, task):
    snapshot = {'task': dump(task)}
    for key, model in DETAILS.items():
        snapshot[key] = [dump(row) for row in session.scalars(select(model).where(model.task_id == task.id))]
    snapshot['task_dependencies'] = [dump(row) for row in session.scalars(select(TaskDependency).where((TaskDependency.task_id == task.id) | (TaskDependency.depends_on_id == task.id)))]
    session.add(TrashItem(kind='task', original_id=task.id, title=task.title,
        deleted_at=datetime.now(timezone.utc).isoformat(), snapshot=json.dumps(snapshot)))
    session.flush()


def preserve_project(session, project):
    session.add(TrashItem(kind='project', original_id=project.id, title=project.name,
        deleted_at=datetime.now(timezone.utc).isoformat(), snapshot=json.dumps({'project': dump(project)})))
    session.flush()
