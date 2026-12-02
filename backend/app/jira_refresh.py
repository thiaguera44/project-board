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
from app.jira_service import FIELDS, PROJECT_BY_CATEGORY, local_project_status, local_task_status, mapping_for, preferences, save_preferences, record, status_info
from app.models import JiraLink, JiraProjectLink, Project, Task
from app.sync_jobs import progress

# Jira status category of an epic -> local project status (fallback when the epic mapping has no choice).
EPIC_STATUS = PROJECT_BY_CATEGORY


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
                snapshot['jira_status'] = status_info((issue.get('fields') or {}).get('status'), 'task', mapping_for(settings, link.project_key or row['key'].rsplit('-', 1)[0]))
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
        if keys is None or (fields is not None and 'status' in fields):
            updated += refresh_linked_status(remote, settings, keys, overwrite_conflicts, conflicts)
        projects_updated = refresh_epic_projects(remote, settings, conflicts) if keys is None else 0
        refreshed_at = datetime.now(timezone.utc).isoformat()
        save_preferences(remote.site, {**preferences(remote.site), 'last_refresh_at': refreshed_at})
    record('refresh', 'success',
           f'{len(issues)} tarefas conferidas, {updated} atualizadas, {len(conflicts)} conflitos.')
    return {'checked': len(issues), 'updated': updated, 'conflicts': conflicts, 'skipped': skipped,
            'projects_updated': projects_updated, 'refreshed_at': refreshed_at}


def known_epic(value):
    """Stored reference for an epic: {'remote': status id, 'local': project status}. Older versions kept only the category."""
    if isinstance(value, dict):
        return value
    return {'category': value} if value else {}


def refresh_epic_projects(remote, settings, conflicts=None):
    """Projects created from an epic follow the epic's status. When both sides changed, it becomes a conflict to decide."""
    from app.routers.jira_management import query
    conflicts = conflicts if conflicts is not None else []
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
            status = ((issue.get('fields') or {}).get('status') or {})
            remote_id = str(status.get('id', ''))
            target = local_project_status(status, mapping_for(settings, link.project_key))
            info = status_info(status, 'project', mapping_for(settings, link.project_key))
            previous = known_epic(known.get(link.epic_key))
            if previous.get('remote') == remote_id:
                # Unchanged in Jira: only refresh the name shown on the project card.
                known[link.epic_key] = {**previous, 'name': info['name'], 'category': info['category'], 'column': info['column']}
            if 'remote' not in previous and 'category' in previous:
                remote_changed = previous['category'] != ((status.get('statusCategory') or {}).get('key', ''))
            else:
                remote_changed = previous.get('remote') != remote_id
            local_changed = 'local' in previous and project.status != previous['local']
            if not remote_changed:
                continue
            if local_changed and project.status != target:
                # Both sides moved since the last agreement: the person decides.
                conflicts.append({'project_id': project.id, 'issue_key': link.epic_key, 'title': project.name, 'field': 'project_status',
                                  'local': project.status, 'remote': target})
                continue
            if project.status != target:
                project.status = target
                changed += 1
            known[link.epic_key] = {'remote': remote_id, 'local': target, 'name': info['name'], 'category': info['category'], 'column': info['column']}
        s.commit()
    save_preferences(remote.site, {**preferences(remote.site), 'epic_status': known})
    return changed


def refresh_linked_status(remote, settings, keys, overwrite_conflicts, conflicts):
    """Tasks linked by hand (not imported) only follow the Jira status; their other fields stay local."""
    from app.routers.jira_management import query
    wanted = {key.upper() for key in keys} if keys is not None else None
    with Session(db.engine) as s:
        rows = s.execute(select(JiraLink, Task, Project).join(Task, Task.id == JiraLink.task_id).join(Project, Project.id == Task.project_id)
                         .where(JiraLink.site == remote.site, JiraLink.origin != 'imported', Task.is_archived.is_(False), Project.is_archived.is_(False))).all()
        links = [(link, task) for link, task, _project in rows if wanted is None or link.issue_key in wanted]
        if not links:
            return 0
        issues = {issue['key']: issue for issue in query(lambda client: client.issues(sorted({link.issue_key for link, _task in links})))}
        changed = 0
        for link, task in links:
            issue = issues.get(link.issue_key)
            if not issue:
                continue
            fields = issue.get('fields') or {}
            project_key = (fields.get('project') or {}).get('key') or link.issue_key.rsplit('-', 1)[0]
            remote_value = local_task_status(fields.get('status') or {}, mapping_for(settings, project_key))
            snapshot = json.loads(link.snapshot or '{}')
            previous = snapshot.get('status')
            snapshot['jira_status'] = status_info(fields.get('status'), 'task', mapping_for(settings, project_key))
            link.snapshot = json.dumps(snapshot)
            if previous is not None and link.last_status and str((fields.get('status') or {}).get('id', '')) == link.last_status:
                # Still the status sent from here: nothing changed in Jira.
                remote_value = previous
            if previous is None:
                # First look at this link: just remember the agreement point.
                snapshot['status'] = remote_value if task.status == remote_value else task.status
                link.snapshot = json.dumps(snapshot)
                continue
            if remote_value == previous or remote_value == task.status:
                if remote_value == task.status and previous != remote_value:
                    snapshot['status'] = remote_value; link.snapshot = json.dumps(snapshot)
                continue
            if task.status != previous and not overwrite_conflicts:
                conflicts.append({'task_id': task.id, 'issue_key': link.issue_key, 'title': task.title, 'field': 'status',
                                  'local': task.status, 'remote': remote_value})
                continue
            task.status = remote_value
            snapshot['status'] = remote_value
            link.snapshot = json.dumps(snapshot)
            changed += 1
        s.commit()
        return changed


def resolve_project(project_id, use):
    """Settle an epic/project status conflict: 'jira' applies the epic status here, 'local' keeps it and, if enabled, sends it."""
    from app.routers import jira
    from app.routers.jira_management import query
    from app.jira_service import epic_link_for, remember_epic, auto_project_status
    with jira.lock:
        remote = jira.client()
        settings = preferences(remote.site)
        with Session(db.engine) as s:
            project = s.get(Project, project_id)
            link = epic_link_for(s, project_id) if project else None
            if not link:
                raise HTTPException(404, 'Este projeto não está ligado a um épico do Jira.')
            issue = query(lambda client: client.issue(link.epic_key))
            status = (issue.get('fields') or {}).get('status') or {}
            target = local_project_status(status, mapping_for(settings, link.project_key))
            if use == 'jira':
                project.status = target
                s.commit()
            epic_key, local = link.epic_key, project.status
            info = status_info(status, 'project', mapping_for(settings, link.project_key))
        remember_epic(remote.site, epic_key, str(status.get('id', '')), local, info)
    record('refresh', 'success', f"{epic_key}: {'status do Jira aplicado ao projeto' if use == 'jira' else 'status do projeto mantido'}.")
    if use == 'local':
        auto_project_status(project_id)
    return {'project_id': project_id, 'status': local}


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
            if not link and chosen == ['status']:
                # Hand-made links only track the status.
                link = s.scalar(select(JiraLink).where(JiraLink.site == remote.site, JiraLink.issue_key == issue['key']))
            if not link:
                raise HTTPException(404, 'Tarefa vinculada não encontrada.')
            snapshot = json.loads(link.snapshot)
            for field in chosen:
                snapshot[field] = values[field]
            link.snapshot = json.dumps(snapshot)
            s.commit()
    record('refresh', 'success', f"{issue['key']}: valores locais mantidos em {', '.join(chosen)}.")
    return {'kept': chosen}
