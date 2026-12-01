"""Automatic refresh of tasks imported from Jira.

Unlike the reviewed import, the refresh never creates tasks or projects: it only
brings Jira changes into tasks that were already imported, keeps local edits that
Jira did not touch, and reports real conflicts (both sides changed the same field)
so the person decides which value stays.
"""
import json
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import database as db
from app.jira_service import FIELDS, preferences, save_preferences, record
from app.models import JiraLink, JiraProjectLink, Project, Task
from app.sync_jobs import progress

# Jira status category of an epic -> local project status.
EPIC_STATUS = {'new': 'planned', 'indeterminate': 'active', 'done': 'done'}


def linked_issue_keys(session, site, keys=None):
    """Imported links whose task and project are still active."""
    rows = session.execute(select(JiraLink, Task, Project).join(Task, Task.id == JiraLink.task_id).join(Project, Project.id == Task.project_id)
                           .where(JiraLink.site == site, JiraLink.origin == 'imported', Task.is_archived.is_(False), Project.is_archived.is_(False)))
    found = sorted({link.issue_key for link, _task, _project in rows})
    if keys is not None:
        wanted = {key.upper() for key in keys}
        found = [key for key in found if key in wanted]
    return found


def refresh_linked(keys=None, fields=None, overwrite_conflicts=False):
    from app.routers import jira
    from app.routers.jira_management import apply_to_task, query, review
    chosen = [field for field in (fields or FIELDS) if field in FIELDS]
    with jira.lock:
        remote = jira.client()
        settings = preferences(remote.site)
        with Session(db.engine) as s:
            issue_keys = linked_issue_keys(s, remote.site, keys)
        progress(0, len(issue_keys) or 1, 'Consultando as tarefas vinculadas no Jira…')
        issues = query(lambda client: client.issues(issue_keys)) if issue_keys else []
        updated = 0
        conflicts, skipped = [], []
        with Session(db.engine) as s:
            for index, issue in enumerate(issues):
                row = review(s, remote, issue, settings)
                task = s.get(Task, row['task_id']) if row['task_id'] else None
                if not task or row['unavailable']:
                    continue
                values = row['values']
                wanted = [field for field in chosen if overwrite_conflicts or field not in row['conflicts']]
                applied, changed = apply_to_task(s, task, row, values, wanted, overwrite_conflicts, skipped)
                link = s.get(JiraLink, task.id)
                snapshot = json.loads(link.snapshot)
                for field in applied:
                    snapshot[field] = values[field]
                link.snapshot = json.dumps(snapshot)
                link.summary = values['title']
                updated += int(changed)
                if not overwrite_conflicts:
                    for field in row['conflicts']:
                        if field in chosen:
                            conflicts.append({'task_id': task.id, 'issue_key': row['key'], 'title': task.title, 'field': field,
                                              'local': getattr(task, field), 'remote': values[field]})
                progress(index + 1, len(issues), 'Atualizando tarefas locais…')
            s.commit()
        projects_updated = refresh_epic_projects(remote, settings) if keys is None else 0
        refreshed_at = datetime.now(timezone.utc).isoformat()
        save_preferences(remote.site, {**preferences(remote.site), 'last_refresh_at': refreshed_at})
    record('refresh', 'success',
           f'{len(issues)} tarefas conferidas, {updated} atualizadas, {len(conflicts)} conflitos.')
    return {'checked': len(issues), 'updated': updated, 'conflicts': conflicts, 'skipped': skipped,
            'projects_updated': projects_updated, 'refreshed_at': refreshed_at}


def refresh_epic_projects(remote, settings):
    """Projects created from an epic follow the epic's status when it changes in Jira."""
    from app.routers.jira_management import query
    with Session(db.engine) as s:
        links = [link for link in s.scalars(select(JiraProjectLink).where(JiraProjectLink.site == remote.site, JiraProjectLink.epic_key != ''))]
        if not links:
            return 0
        epics = {issue['key']: issue for issue in query(lambda client: client.issues(sorted({link.epic_key for link in links})))}
        known = dict(settings.get('epic_status', {}))
        changed = 0
        for link in links:
            issue = epics.get(link.epic_key)
            project = s.get(Project, link.project_id)
            if not issue or not project or project.is_archived:
                continue
            category = (((issue.get('fields') or {}).get('status') or {}).get('statusCategory') or {}).get('key', '')
            target = EPIC_STATUS.get(category)
            # Only a change on the Jira side moves the project, so a local choice is kept until the epic moves again.
            if target and known.get(link.epic_key) != category:
                if project.status != target:
                    project.status = target
                    changed += 1
                known[link.epic_key] = category
        s.commit()
    save_preferences(remote.site, {**preferences(remote.site), 'epic_status': known})
    return changed


def keep_local(issue_key, fields):
    """Keep the local values: Jira's current values become the new reference, so they stop being offered."""
    from app.routers import jira
    from app.routers.jira_management import query
    from app.jira_service import issue_values
    chosen = [field for field in fields if field in FIELDS]
    if not chosen:
        raise HTTPException(422, 'Informe os campos a manter.')
    with jira.lock:
        remote = jira.client()
        issue = query(lambda client: client.issue(issue_key.upper()))
        values = issue_values(issue, preferences(remote.site))
        with Session(db.engine) as s:
            link = s.scalar(select(JiraLink).where(JiraLink.site == remote.site, JiraLink.issue_key == issue['key'], JiraLink.origin == 'imported'))
            if not link:
                raise HTTPException(404, 'Tarefa importada não encontrada.')
            snapshot = json.loads(link.snapshot)
            for field in chosen:
                snapshot[field] = values[field]
            link.snapshot = json.dumps(snapshot)
            s.commit()
    record('refresh', 'success', f"{issue['key']}: valores locais mantidos em {', '.join(chosen)}.")
    return {'kept': chosen}
