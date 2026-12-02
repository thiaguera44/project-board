"""Jira mappings and synchronization shared by routes and timer hooks."""
import json
import re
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

TASK_STATUSES = ('todo', 'doing', 'waiting', 'done')
PROJECT_STATUSES = ('planned', 'active', 'waiting', 'done')
TASK_BY_CATEGORY = {'new': 'todo', 'indeterminate': 'doing', 'done': 'done'}
PROJECT_BY_CATEGORY = {'new': 'planned', 'indeterminate': 'active', 'done': 'done'}

def mapping_for(settings, project_key):
    return settings.get('mappings', {}).get(project_key, {}) or {}

# In-progress Jira statuses whose name means "waiting" go to the Em aguardo column (same rule as the screen).
WAITING_NAME = re.compile(r'aguard|paralis|bloque|espera|pend|pausad|hold|wait', re.I)
CATEGORY_OF = {'todo': 'new', 'doing': 'indeterminate', 'waiting': 'indeterminate', 'done': 'done',
               'planned': 'new', 'active': 'indeterminate'}

def _mapped(status, incoming, destinations, statuses, by_category, default):
    """Jira status -> local value: explicit choice, then the remembered destination, then a "waiting" name, then the category."""
    status_id = str((status or {}).get('id', ''))
    if (incoming or {}).get(status_id) in statuses:
        return incoming[status_id]
    local = next((value for value in statuses if (destinations or {}).get(value) == status_id), None)
    if local:
        return local
    category = (((status or {}).get('statusCategory') or {}).get('key')) or 'new'
    if category == 'indeterminate' and 'waiting' in statuses and WAITING_NAME.search(str((status or {}).get('name', ''))):
        return 'waiting'
    return by_category.get(category, default)

def local_task_status(status, mapping):
    return _mapped(status, mapping.get('incoming'), mapping, TASK_STATUSES, TASK_BY_CATEGORY, 'todo')

def local_project_status(status, mapping):
    return _mapped(status, mapping.get('epic_incoming'), mapping.get('epic'), PROJECT_STATUSES, PROJECT_BY_CATEGORY, 'active')

def status_on_move(settings):
    """Send the Jira status when a card changes column or a project changes status (on unless turned off)."""
    return settings.get('status_on_move', True) is not False

def status_info(status, kind=None, mapping=None):
    """Compact Jira status kept locally: id, name, category and, when known, the local column it means."""
    status = status or {}
    info = {'id': str(status.get('id', '')), 'name': str(status.get('name', '')),
            'category': ((status.get('statusCategory') or {}).get('key')) or 'new'}
    if kind:
        info['column'] = column_of(info, kind, mapping or {})
    return info

def column_of(info, kind, mapping):
    raw = {'id': info['id'], 'name': info['name'], 'statusCategory': {'key': info['category']}}
    return local_task_status(raw, mapping) if kind == 'task' else local_project_status(raw, mapping)

def status_options(remote, key, column, kind, mapping):
    """Jira statuses this issue can be in for a local column: the current one and the allowed transitions.

    Only statuses that come back to the same column are offered, so a choice never bounces the card.
    When none matches (e.g. a workflow without a "waiting" status) the statuses of the same category are offered."""
    current = status_info(remote.issue(key)['fields'].get('status'), kind, mapping)
    seen, candidates = {current['id']}, [current]
    for transition in remote.transitions(key):
        info = status_info(transition.get('to'), kind, mapping)
        if info['id'] and info['id'] not in seen:
            seen.add(info['id']); candidates.append(info)
    options = [item for item in candidates if item['column'] == column]
    fallback = not options
    if fallback:
        options = [item for item in candidates if item['category'] == CATEGORY_OF.get(column)]
    destinations = mapping if kind == 'task' else (mapping.get('epic') or {})
    remembered = str(destinations.get(column) or '')
    return {'current': current, 'column': column, 'options': options, 'fallback': fallback,
            'remembered': remembered if any(item['id'] == remembered for item in options) else ''}

def remember_choice(site, project_key, kind, column, status_id):
    """The chosen Jira status becomes the default for this column of the Jira project (learned, no setup screen)."""
    settings = preferences(site)
    mappings = dict(settings.get('mappings', {}))
    mapping = dict(mappings.get(project_key) or {})
    columns = TASK_STATUSES if kind == 'task' else PROJECT_STATUSES
    destinations = mapping if kind == 'task' else dict(mapping.get('epic') or {})
    for other in columns:
        if other != column and str(destinations.get(other) or '') == status_id:
            destinations[other] = ''
    destinations[column] = status_id
    incoming_key = 'incoming' if kind == 'task' else 'epic_incoming'
    incoming = dict(mapping.get(incoming_key) or {})
    if incoming.get(status_id) and incoming[status_id] != column:
        incoming[status_id] = column
    if kind != 'task':
        mapping['epic'] = destinations
    mapping[incoming_key] = incoming
    mappings[project_key] = mapping
    save_preferences(site, {**preferences(site), 'mappings': mappings})
    return mapping

def issue_values(issue, settings):
    fields=issue['fields'];status=fields.get('status') or {};project=fields.get('project') or {}
    key=project.get('key') or issue['key'].rsplit('-',1)[0]
    mapping=mapping_for(settings,key)
    priority=fields.get('priority') or {}
    return dict(title=fields['summary'],status=local_task_status(status,mapping),due_date=fields.get('duedate') or '',estimated_hours=(fields.get('timeoriginalestimate') or 0)/3600,assignee=(fields.get('assignee') or {}).get('displayName') or settings.get('fallback_assignee',''),priority={'1':'critical','2':'high','3':'medium','4':'low','5':'low'}.get(str(priority.get('id')),'medium'))

def transition_to(remote, key, target):
    """Move a Jira issue to the target status through an allowed workflow transition."""
    current=remote.issue(key)['fields'].get('status') or {}
    if str(current.get('id'))==target:return
    transition=next((t for t in remote.transitions(key) if str(t.get('to',{}).get('id'))==target),None)
    if not transition:raise JiraError('O workflow não permite esta transição. Altere o status no Jira ou escolha outro destino.',True)
    if any(f.get('required') and not f.get('hasDefaultValue') for f in transition.get('fields',{}).values()):
        raise JiraError('Esta transição exige campos adicionais. Conclua-a no Jira.',True)
    remote.transition(key,transition['id'])

def _pick(options, target):
    """Status to send: the remembered one, or the only compatible one. None means the person chooses."""
    if options['fallback']:
        return target if any(item['id'] == target for item in options['options']) else None
    if any(item['id'] == target for item in options['options']):
        return target
    return options['options'][0]['id'] if len(options['options']) == 1 else None

def _save_task_link(task_id, info, column, sent=None, error=''):
    with Session(db.engine) as s:
        link = s.get(JiraLink, task_id)
        if not link:
            return
        snapshot = json.loads(link.snapshot or '{}')
        snapshot['jira_status'] = {**info, 'column': column if sent else info.get('column', '')}
        if sent:
            # The sent status becomes the reference, so the next refresh does not see it as a Jira change.
            link.last_status = sent
            snapshot['status'] = column
        link.snapshot = json.dumps(snapshot)
        link.status_error = error
        s.commit()

def sync_status(task_id, automatic=False):
    """Send the column of a linked task to Jira.

    Nothing is sent when the Jira status already belongs to the column. Otherwise the remembered status
    (or the only compatible one) is sent; with several options the card asks the person to choose."""
    from app.routers import jira
    key = ''
    with jira.lock:
        try:
            with Session(db.engine) as s:
                task=s.get(Task,task_id);link=s.get(JiraLink,task_id)
                if not task or not link:return False
                site=link.site;key=link.issue_key;project_key=link.project_key or key.rsplit('-',1)[0];column=task.status
                settings=preferences(site);mapping=mapping_for(settings,project_key)
                if automatic and not status_on_move(settings):return False
                for other in s.scalars(select(JiraLink).where(JiraLink.site==site,JiraLink.issue_key==key,JiraLink.task_id!=task_id)):
                    other_task=s.get(Task,other.task_id)
                    if other_task and not other_task.is_archived and other_task.status!=task.status:
                        raise HTTPException(409,'Tarefas locais vinculadas ao mesmo item têm status diferentes. Resolva a diferença antes de sincronizar.')
            remote=jira.client()
            if remote.site!=site:raise HTTPException(409,'O vínculo pertence a outro site Jira.')
            options=status_options(remote,key,column,'task',mapping)
            current=options['current']
            if current['column']==column:
                _save_task_link(task_id,current,column,current['id'])
                return False
            target=_pick(options,str(mapping.get(column) or ''))
            if not target:
                _save_task_link(task_id,current,column)
                record('status','success',f'{key}: escolha o status do Jira no cartão (há mais de uma opção para esta coluna).')
                return False
            transition_to(remote,key,target)
            chosen=next(item for item in options['options'] if item['id']==target)
            remember_choice(site,project_key,'task',column,target)
            _save_task_link(task_id,chosen,column,target)
            record('status','success',f'{key}: status sincronizado ({chosen["name"] or target}).');return True
        except (JiraError,HTTPException) as exc:
            message=exc.detail if isinstance(exc,HTTPException) else str(exc)
            with Session(db.engine) as s:
                link=s.get(JiraLink,task_id)
                if link:link.status_error=message;s.commit()
            record('status','error',f'{key or "Tarefa"}: {message}')
            raise HTTPException(502,message)

def choose_task_status(task_id, status_id, column=None):
    """The person picked a Jira status on the card or in the task: send it and remember it for the column."""
    from app.routers import jira
    with jira.lock:
        with Session(db.engine) as s:
            task=s.get(Task,task_id);link=s.get(JiraLink,task_id)
            if not task:raise HTTPException(404,'Tarefa não encontrada')
            if not link:raise HTTPException(409,'Esta tarefa não está vinculada ao Jira.')
            site=link.site;key=link.issue_key;project_key=link.project_key or key.rsplit('-',1)[0];column=column or task.status
        remote=jira.client()
        if remote.site!=site:raise HTTPException(409,'O vínculo pertence a outro site Jira.')
        try:
            options=status_options(remote,key,column,'task',mapping_for(preferences(site),project_key))
            chosen=next((item for item in options['options'] if item['id']==str(status_id)),None)
            if not chosen:raise HTTPException(422,'Este status do Jira não corresponde à coluna da tarefa.')
            transition_to(remote,key,chosen['id'])
        except JiraError as exc:
            with Session(db.engine) as s:
                link=s.get(JiraLink,task_id)
                if link:link.status_error=str(exc);s.commit()
            record('status','error',f'{key}: {exc}');raise HTTPException(502,str(exc))
        remember_choice(site,project_key,'task',column,chosen['id'])
        _save_task_link(task_id,chosen,column,chosen['id'])
    record('status','success',f'{key}: status do Jira alterado para {chosen["name"] or chosen["id"]}.')
    return {'jira_status':{**chosen,'column':column}}

def auto_status(task_id):
    with Session(db.engine) as s:
        link=s.get(JiraLink,task_id)
        if not link or not status_on_move(preferences(link.site)):return
    try:
        from app.sync_jobs import start
        start('jira','status',{'task_id':task_id,'automatic':True})
    except HTTPException:pass

def epic_link_for(session, project_id):
    from app.models import JiraProjectLink
    return session.scalar(select(JiraProjectLink).where(JiraProjectLink.project_id==project_id,JiraProjectLink.epic_key!=''))

def remember_epic(site, epic_key, remote_id, local_status, info=None):
    """Last agreed epic status (Jira id) and project status, used to tell which side changed.
    `info` keeps the Jira status name and the column it means, shown on the project card."""
    settings=preferences(site);known=dict(settings.get('epic_status',{}))
    previous=known.get(epic_key) if isinstance(known.get(epic_key),dict) else {}
    known[epic_key]={'remote':str(remote_id),'local':local_status,'name':(info or {}).get('name',previous.get('name','') if previous.get('remote')==str(remote_id) else ''),
                     'category':(info or {}).get('category',previous.get('category','')),'column':(info or {}).get('column',local_status)}
    save_preferences(site,{**settings,'epic_status':known})

def sync_project_status(project_id, automatic=False):
    """Local project status -> its epic in Jira, with the same rules as tasks (remembered or only compatible status)."""
    from app.routers import jira
    key=''
    with jira.lock:
        try:
            with Session(db.engine) as s:
                project=s.get(Project,project_id);link=epic_link_for(s,project_id) if project else None
                if not project or not link:
                    if automatic:return False
                    raise HTTPException(404,'Este projeto não está ligado a um épico do Jira.')
                site=link.site;key=link.epic_key;status=project.status;project_key=link.project_key
            settings=preferences(site);mapping=mapping_for(settings,project_key)
            if automatic and not status_on_move(settings):return False
            remote=jira.client()
            if remote.site!=site:raise HTTPException(409,'O vínculo pertence a outro site Jira.')
            options=status_options(remote,key,status,'project',mapping)
            current=options['current']
            if current['column']==status:
                remember_epic(site,key,current['id'],status,current);return False
            target=_pick(options,str((mapping.get('epic') or {}).get(status) or ''))
            if not target:
                record('status','success',f'{key}: escolha o status do épico no projeto (há mais de uma opção).')
                return False
            transition_to(remote,key,target)
            chosen=next(item for item in options['options'] if item['id']==target)
            remember_choice(site,project_key,'project',status,target)
            remember_epic(site,key,target,status,{**chosen,'column':status})
            record('status','success',f'{key}: status do épico sincronizado.');return True
        except (JiraError,HTTPException) as exc:
            message=exc.detail if isinstance(exc,HTTPException) else str(exc)
            record('status','error',f'{key or "Projeto"}: {message}')
            raise HTTPException(502,message)

def choose_project_status(project_id, status_id, column=None):
    """The person picked the epic status on the project: send it and remember it for that project status."""
    from app.routers import jira
    with jira.lock:
        with Session(db.engine) as s:
            project=s.get(Project,project_id);link=epic_link_for(s,project_id) if project else None
            if not project:raise HTTPException(404,'Projeto não encontrado')
            if not link:raise HTTPException(409,'Este projeto não está ligado a um épico do Jira.')
            site=link.site;key=link.epic_key;project_key=link.project_key;column=column or project.status
        remote=jira.client()
        if remote.site!=site:raise HTTPException(409,'O vínculo pertence a outro site Jira.')
        try:
            options=status_options(remote,key,column,'project',mapping_for(preferences(site),project_key))
            chosen=next((item for item in options['options'] if item['id']==str(status_id)),None)
            if not chosen:raise HTTPException(422,'Este status do Jira não corresponde ao status do projeto.')
            transition_to(remote,key,chosen['id'])
        except JiraError as exc:
            record('status','error',f'{key}: {exc}');raise HTTPException(502,str(exc))
        remember_choice(site,project_key,'project',column,chosen['id'])
        remember_epic(site,key,chosen['id'],column,{**chosen,'column':column})
    record('status','success',f'{key}: status do épico alterado para {chosen["name"] or chosen["id"]}.')
    return {'jira_status':{**chosen,'column':column}}

def task_status_options(task_id, column=None):
    from app.routers import jira
    with Session(db.engine) as s:
        task=s.get(Task,task_id);link=s.get(JiraLink,task_id)
        if not task:raise HTTPException(404,'Tarefa não encontrada')
        if not link:raise HTTPException(409,'Esta tarefa não está vinculada ao Jira.')
        site=link.site;key=link.issue_key;project_key=link.project_key or key.rsplit('-',1)[0];column=column or task.status
    remote=jira.client()
    try:options=status_options(remote,key,column,'task',mapping_for(preferences(site),project_key))
    except JiraError as exc:raise HTTPException(502,str(exc))
    # Keep what Jira says now, so the card shows it even before any change.
    with Session(db.engine) as s:
        link=s.get(JiraLink,task_id)
        if link:
            snapshot=json.loads(link.snapshot or '{}');snapshot['jira_status']=options['current'];link.snapshot=json.dumps(snapshot);s.commit()
    return options

def project_status_options(project_id, column=None):
    from app.routers import jira
    with Session(db.engine) as s:
        project=s.get(Project,project_id);link=epic_link_for(s,project_id) if project else None
        if not project:raise HTTPException(404,'Projeto não encontrado')
        if not link:raise HTTPException(409,'Este projeto não está ligado a um épico do Jira.')
        site=link.site;key=link.epic_key;project_key=link.project_key;column=column or project.status
    remote=jira.client()
    try:options=status_options(remote,key,column,'project',mapping_for(preferences(site),project_key))
    except JiraError as exc:raise HTTPException(502,str(exc))
    return options

def auto_project_status(project_id):
    with Session(db.engine) as s:
        link=epic_link_for(s,project_id)
        if not link or not status_on_move(preferences(link.site)):return
    try:
        from app.sync_jobs import start
        start('jira','project_status',{'project_id':project_id,'automatic':True})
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
