"""Reviewable Jira imports and integration management."""
import json
from datetime import datetime
from typing import Literal
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import database as db
from app.jira import JiraError
from app.models import JiraLink, JiraWorklog, JiraProjectLink, JiraLog, Task, Project, Entry, ActiveTimer, TaskDependency
from app.serialization import dump
from app.jira_service import FIELDS, preferences, save_preferences, issue_values, record, sync_status
from app.sync_jobs import progress
from app.routers import jira

router=APIRouter(prefix='/api/integrations/jira')

def query(operation):
    try:return operation(jira.client())
    except JiraError as exc:raise HTTPException(502,str(exc))

@router.get('/projects')
def projects(refresh:bool=False):return query(lambda remote:remote.projects(refresh))

@router.get('/projects/{key}/issues')
def search(key:str,q:str=''):
    return query(lambda remote:remote.search(key.upper(),q,101))

@router.get('/projects/{key}/epics')
def epics(key:str,assignee:str='',q:str='',include_completed:bool=False):
    """Light list of the project's epics, so the user picks what to import instead of loading everything."""
    rows=query(lambda remote:remote.epics(key.upper(),assignee.strip(),q,include_completed))
    remote=jira.client()
    with Session(db.engine) as s:
        linked={link.epic_key for link in s.scalars(select(JiraProjectLink).where(JiraProjectLink.site==remote.site,JiraProjectLink.project_key==key.upper(),JiraProjectLink.epic_key!=''))}
    return [{**row,'imported':row['key'] in linked} for row in rows]

@router.get('/projects/{key}/users')
def users(key:str,q:str=''):return query(lambda remote:remote.assignable_users(key.upper(),q))

@router.get('/projects/{key}/issue-types')
def issue_types(key:str):return query(lambda remote:remote.issue_types(key.upper()))

@router.get('/projects/{key}/statuses')
def statuses(key:str):return query(lambda remote:remote.project_statuses(key.upper()))

@router.get('/preferences')
def get_preferences():return preferences(jira.client().site)

TaskStatus=Literal['todo','doing','waiting','done']
ProjectStatus=Literal['planned','active','waiting','done']
class EpicTargets(BaseModel):
    planned:str='';active:str='';waiting:str='';done:str=''
class Mapping(BaseModel):
    """Per Jira project. Task columns: one destination each (sending) plus any number of Jira statuses
    mapped to each column (receiving). The same for projects created from epics."""
    todo:str='';doing:str='';waiting:str='';done:str='';enabled:bool=False
    incoming:dict[str,TaskStatus]=Field(default_factory=dict,max_length=300)
    epic:EpicTargets=Field(default_factory=EpicTargets)
    epic_incoming:dict[str,ProjectStatus]=Field(default_factory=dict,max_length=300)
    epic_enabled:bool=False
class PreferencesInput(BaseModel):
    auto_sync_hours:bool=False
    fallback_assignee:str=Field(default='',max_length=120)
    # Status choices are learned from the cards (see choose_task_status). The screen no longer sends them:
    # when omitted, the saved ones are kept; when sent, they replace the choices of those Jira projects.
    mappings:dict[str,Mapping]|None=Field(default=None,max_length=500)
    refresh_on_open:bool=True
    status_on_move:bool=True

@router.put('/preferences')
def put_preferences(data:PreferencesInput):
    with jira.lock:
        remote=jira.client()
        current=preferences(remote.site)
        values=data.model_dump(exclude={'mappings'})
        if data.mappings is not None:
            for key,mapping in data.mappings.items():
                ids={str(row['id']) for row in query(lambda client:client.project_statuses(key))}
                used=[mapping.todo,mapping.doing,mapping.waiting,mapping.done,*mapping.epic.model_dump().values(),*mapping.incoming,*mapping.epic_incoming]
                if any(value and value not in ids for value in used):
                    raise HTTPException(422,'Um dos status não pertence ao projeto Jira selecionado.')
            values['mappings']={**current.get('mappings',{}),**{key:mapping.model_dump() for key,mapping in data.mappings.items()}}
        return save_preferences(remote.site,{**current,**values})

def review(session,remote,issue,settings,loaded=None):
    values=issue_values(issue,settings)
    fields=issue.get('fields') or {};issue_type=fields.get('issuetype') or {};parent=fields.get('parent') or {};parent_fields=parent.get('fields') or {}
    links=loaded['links'].get(issue['key'],[]) if loaded else list(session.scalars(select(JiraLink).where(JiraLink.site==remote.site,JiraLink.issue_key==issue['key'])))
    imported=next((link for link in links if link.origin=='imported'),None)
    task=loaded['tasks'].get(imported.task_id) if loaded and imported else session.get(Task,imported.task_id) if imported else None
    previous=json.loads(imported.snapshot) if imported else {}
    if imported and imported.last_status and 'status' in previous and str((fields.get('status') or {}).get('id',''))==imported.last_status:
        values['status']=previous['status']  # still the Jira status sent from here
    changes=[];conflicts=[]
    for field,value in values.items():
        if task and getattr(task,field)!=value:
            changes.append(field)
            if field in previous and getattr(task,field)!=previous[field] and value!=previous[field]:conflicts.append(field)
    is_epic=issue_type.get('hierarchyLevel')==1 or str(issue_type.get('name','')).casefold() in ('epic','épico')
    epic_link=loaded['epic_links'].get(issue['key']) if loaded and is_epic else session.scalar(select(JiraProjectLink).where(JiraProjectLink.site==remote.site,JiraProjectLink.epic_key==issue['key'])) if is_epic else None
    epic_project=loaded['projects'].get(epic_link.project_id) if loaded and epic_link else session.get(Project,epic_link.project_id) if epic_link else None
    task_project=loaded['projects'].get(task.project_id) if loaded and task else session.get(Project,task.project_id) if task else None
    unavailable=bool(imported and (not task or task.is_archived or not task_project or task_project.is_archived)) or bool(epic_link and (not epic_project or epic_project.is_archived))
    kind='updated' if task and (not previous or any(values[field]!=previous.get(field) for field in FIELDS)) else 'unchanged' if task or epic_project else 'new'
    return {'key':issue['key'],'values':values,'task_id':task.id if task else None,'local':{field:getattr(task,field) for field in FIELDS} if task else None,'kind':kind,'changes':changes,'conflicts':conflicts,'unavailable':unavailable,'linked_count':len(links),'remote_status':(fields.get('status') or {}).get('name',''),'issue_type':issue_type.get('name',''),'issue_type_id':str(issue_type.get('id','')),'hierarchy_level':issue_type.get('hierarchyLevel'),'is_subtask':bool(issue_type.get('subtask')),'is_epic':is_epic,'epic_project_id':epic_project.id if epic_project else None,'parent_key':parent.get('key',''),'parent_summary':parent_fields.get('summary',''),'parent_type':(parent_fields.get('issuetype') or {}).get('name','')}

@router.get('/projects/{key}/preview')
def preview(key:str,include_completed:bool=False,incremental:bool=True,epic_key:str='',limit:int=301,epic_keys:str='',assignee:str='',types:str='',updated_days:int=0):
    with jira.lock:
        remote=jira.client();settings=preferences(remote.site)
        key=key.upper();epic_key=epic_key.strip().upper()
        if epic_key and epic_key.rsplit('-',1)[0]!=key:raise HTTPException(422,'O épico não pertence ao projeto Jira selecionado.')
        if limit<0 or limit>10000:raise HTTPException(422,'O limite da prévia é inválido.')
        chosen=[item.strip().upper() for item in epic_keys.split(',') if item.strip()]
        if len(chosen)>50:raise HTTPException(422,'Escolha no máximo 50 épicos por vez.')
        filters={'assignee':assignee.strip(),'types':[item.strip() for item in types.split(',') if item.strip()],'updated_days':updated_days}
        if epic_key and not chosen and not any(filters.values()):issues=query(lambda client:client.epic_issues(epic_key))
        else:
            if epic_key and epic_key not in chosen:chosen.append(epic_key)
            # Chosen epics bring the epic itself and its children; other filters narrow it further. No limit: the epics bound the size.
            issues=query(lambda client:client.search(key,limit=None if chosen else (limit or None),include_completed=include_completed,epics=chosen,**filters))
        with Session(db.engine) as s:
            issue_keys=[issue['key'] for issue in issues]
            links=list(s.scalars(select(JiraLink).where(JiraLink.site==remote.site,JiraLink.issue_key.in_(issue_keys)))) if issue_keys else []
            links_by_issue={issue_key:[] for issue_key in issue_keys}
            for link in links:links_by_issue.setdefault(link.issue_key,[]).append(link)
            task_ids={link.task_id for link in links};tasks={task.id:task for task in s.scalars(select(Task).where(Task.id.in_(task_ids)))} if task_ids else {}
            epic_links=list(s.scalars(select(JiraProjectLink).where(JiraProjectLink.site==remote.site,JiraProjectLink.epic_key.in_(issue_keys)))) if issue_keys else []
            epic_links_by_key={link.epic_key:link for link in epic_links}
            project_ids={task.project_id for task in tasks.values()}|{link.project_id for link in epic_links}
            projects={project.id:project for project in s.scalars(select(Project).where(Project.id.in_(project_ids)))} if project_ids else {}
            loaded={'links':links_by_issue,'tasks':tasks,'epic_links':epic_links_by_key,'projects':projects}
            rows=[review(s,remote,issue,settings,loaded) for issue in issues]
        if not include_completed:rows=[row for row in rows if row['values']['status']!='done']
        if incremental:rows=[row for row in rows if row['kind']!='unchanged' or row['unavailable']]
        return rows

class ImportInput(BaseModel):
    keys:list[str]=Field(min_length=1,max_length=10000)
    fields:list[Literal['title','status','due_date','estimated_hours','assignee','priority']]=Field(default_factory=lambda:list(FIELDS),min_length=1)
    overwrite_conflicts:bool=False
    group_by_epic:bool=False

def epic_ancestor(remote,issue,cache):
    current=issue;seen=set()
    for _ in range(6):
        fields=current.get('fields') or {};issue_type=fields.get('issuetype') or {}
        if issue_type.get('hierarchyLevel')==1 or str(issue_type.get('name','')).casefold() in ('epic','épico'):return current
        parent=fields.get('parent') or {};parent_key=parent.get('key','');parent_fields=parent.get('fields') or {};parent_type=parent_fields.get('issuetype') or {}
        if parent_key and (parent_type.get('hierarchyLevel')==1 or str(parent_type.get('name','')).casefold() in ('epic','épico')):
            return {'key':parent_key,'fields':parent_fields}
        if not parent_key or parent_key in seen:return None
        seen.add(parent_key)
        if parent_key not in cache:cache[parent_key]=query(lambda client:client.issue(parent_key))
        current=cache[parent_key]
    return None

def safety_backup():
    if db.engine.url.database==':memory:':return ''
    from app.routers.backup import export_backup
    folder=db.database_path.parent/'automatic_backups';folder.mkdir(parents=True,exist_ok=True)
    path=folder/f"before_jira_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.json"
    temporary=path.with_suffix('.tmp')
    try:
        temporary.write_text(json.dumps(export_backup(),ensure_ascii=False),encoding='utf-8');temporary.replace(path)
    except OSError as exc:
        temporary.unlink(missing_ok=True)
        raise HTTPException(500,'Não foi possível criar o backup antes da importação.') from exc
    for old in sorted(folder.glob('before_jira_*.json'),reverse=True)[10:]:old.unlink(missing_ok=True)
    return str(path)

def apply_to_task(s,task,row,values,fields,overwrite_conflicts,skipped):
    """Apply Jira values to an existing local task, keeping local edits Jira did not touch.

    Returns the fields actually taken from Jira and whether the task changed.
    Shared by the reviewed import and the automatic refresh of linked tasks.
    """
    previous=json.loads(s.get(JiraLink,task.id).snapshot)
    fields=[field for field in fields if overwrite_conflicts or field not in previous or values[field]!=previous[field] or getattr(task,field)==values[field]]
    if 'status' in fields and values['status']=='done' and task.status!='done':
        dependencies=list(s.scalars(select(TaskDependency).where(TaskDependency.task_id==task.id)))
        if task.recurrence!='none' or any(s.get(Task,d.depends_on_id).status!='done' for d in dependencies):
            fields.remove('status');skipped.append(f"{row['key']}: conclua localmente para respeitar dependências e recorrência.")
        else:
            # A finished task must not keep counting time: register what was tracked.
            from app.routers.time_entries import finish_timer
            running=s.scalar(select(ActiveTimer).where(ActiveTimer.task_id==task.id))
            if running:finish_timer(s,running,task)
    if 'due_date' in fields and task.recurrence!='none' and (not values['due_date'] or task.recurrence_end and values['due_date']>task.recurrence_end):
        fields.remove('due_date');skipped.append(f"{row['key']}: prazo incompatível com a recorrência local.")
    changed=any(getattr(task,field)!=values[field] for field in fields)
    for field in fields:setattr(task,field,values[field])
    return fields,changed

@router.post('/projects/{key}/import')
def import_issues(key:str,data:ImportInput):
    with jira.lock:
        remote=jira.client();key=key.upper();settings=preferences(remote.site)
        keys=list(dict.fromkeys(issue_key.upper() for issue_key in data.keys))
        issues=query(lambda client:client.issues(keys))
        progress(len(keys),len(keys)*2,'Tarefas Jira consultadas em lote…')
        if any(issue['key'].rsplit('-',1)[0]!=key for issue in issues):raise HTTPException(422,'Selecione somente tarefas deste projeto.')
        backup=safety_backup();created=updated=projects_created=tasks_moved=0;skipped=[];cache={issue['key']:issue for issue in issues}
        with Session(db.engine) as s:
            project_link=s.scalar(select(JiraProjectLink).where(JiraProjectLink.site==remote.site,JiraProjectLink.project_key==key,JiraProjectLink.epic_key==''))
            project=s.get(Project,project_link.project_id) if project_link else None
            if project_link and (not project or project.is_archived):raise HTTPException(409,'Restaure o projeto local antes de importar novamente.')
            if not project and not data.group_by_epic:
                project=Project(name=(issues[0]['fields'].get('project') or {}).get('name',key),description=f'Importado do Jira: {key}')
                s.add(project);s.flush();s.add(JiraProjectLink(site=remote.site,project_key=key,project_id=project.id,epic_key=''))
            for index,issue in enumerate(issues):
                progress(len(issues)+index+1,len(issues)*2,'Preparando alterações locais…', {'issue_key':issue['key'],'state':'Preparada'})
                row=review(s,remote,issue,settings);values=row['values']
                if row['unavailable']:
                    skipped.append(f"{row['key']}: restaure a tarefa local antes de reimportar.");continue
                epic=epic_ancestor(remote,issue,cache) if data.group_by_epic else None
                target_project=project
                if data.group_by_epic and epic:
                    epic_link=s.scalar(select(JiraProjectLink).where(JiraProjectLink.site==remote.site,JiraProjectLink.project_key==key,JiraProjectLink.epic_key==epic['key']))
                    target_project=s.get(Project,epic_link.project_id) if epic_link else None
                    if epic_link and (not target_project or target_project.is_archived):
                        skipped.append(f"{row['key']}: restaure o projeto do épico {epic['key']}.");continue
                    if not target_project:
                        target_project=Project(name=(epic.get('fields') or {}).get('summary') or epic['key'],description=f"Épico Jira {epic['key']} · {key}")
                        s.add(target_project);s.flush();s.add(JiraProjectLink(site=remote.site,project_key=key,project_id=target_project.id,epic_key=epic['key']));projects_created+=1
                    if row['is_epic']:continue
                if not target_project:
                    target_project=Project(name=(issue['fields'].get('project') or {}).get('name',key),description=f'Importado do Jira: {key}')
                    s.add(target_project);s.flush();s.add(JiraProjectLink(site=remote.site,project_key=key,project_id=target_project.id,epic_key=''));project=target_project
                task=s.get(Task,row['task_id']) if row['task_id'] else None
                fields=[field for field in data.fields if data.overwrite_conflicts or field not in row['conflicts']]
                if task:
                    if data.group_by_epic and task.project_id!=target_project.id:task.project_id=target_project.id;tasks_moved+=1
                    fields,changed=apply_to_task(s,task,row,values,fields,data.overwrite_conflicts,skipped)
                    if changed:updated+=1
                    link=s.get(JiraLink,task.id);snapshot=json.loads(link.snapshot)
                else:
                    task=Task(project_id=target_project.id,**values);s.add(task);s.flush();created+=1
                    link=JiraLink(task_id=task.id,site=remote.site,issue_key=issue['key'],origin='imported',summary=values['title'],project_key=key)
                    snapshot=dict(values);s.add(link)
                for field in fields:snapshot[field]=values[field]
                link.snapshot=json.dumps(snapshot);link.summary=values['title']
                if row['conflicts'] and not data.overwrite_conflicts:skipped.append(f"{row['key']}: alterações locais preservadas em {', '.join(row['conflicts'])}.")
            s.commit()
        record('import','success',f'{key}: {created} tarefas criadas, {updated} atualizadas, {projects_created} projetos de épico criados.')
        return {'created':created,'updated':updated,'projects_created':projects_created,'tasks_moved':tasks_moved,'skipped':skipped,'backup_created':bool(backup)}

@router.delete('/projects/{key}/imports')
def remove_imports(key:str):
    from app.trash_service import preserve_task,preserve_project,DETAILS
    with jira.lock:
        site=jira.client().site
        with Session(db.engine) as s:
            tasks=[task for link in s.scalars(select(JiraLink).where(JiraLink.site==site,JiraLink.project_key==key.upper(),JiraLink.origin=='imported')) if (task:=s.get(Task,link.task_id))]
            ids=[task.id for task in tasks]
            if ids and s.scalar(select(ActiveTimer).where(ActiveTimer.task_id.in_(ids))):raise HTTPException(409,'Pare os cronômetros destas tarefas antes de remover a importação.')
            safety_backup()
            project_ids={task.project_id for task in tasks}|{link.project_id for link in s.scalars(select(JiraProjectLink).where(JiraProjectLink.site==site,JiraProjectLink.project_key==key.upper()))}
            for task in tasks:preserve_task(s,task)
            for task in tasks:
                for model in DETAILS.values():
                    for row in s.scalars(select(model).where(model.task_id==task.id)):s.delete(row)
                for row in s.scalars(select(TaskDependency).where((TaskDependency.task_id==task.id)|(TaskDependency.depends_on_id==task.id))):s.delete(row)
                s.delete(task)
            s.flush();projects_removed=0
            for project_id in project_ids:
                mapped=s.scalar(select(JiraProjectLink).where(JiraProjectLink.site==site,JiraProjectLink.project_key==key.upper(),JiraProjectLink.project_id==project_id))
                project=s.get(Project,project_id)
                if mapped and project and not s.scalar(select(Task).where(Task.project_id==project_id)):
                    preserve_project(s,project);s.delete(project);projects_removed+=1
            s.commit()
        record('remove','success',f'{key}: {len(ids)} tarefas importadas movidas para a lixeira.')
        return {'removed':len(ids),'projects_removed':projects_removed}

@router.delete('/projects/{key}/unavailable-links/{issue_key}')
def release_unavailable_links(key:str,issue_key:str):
    """Detach only stale Jira links so an archived/deleted item can be imported again."""
    result=release_unavailable_links_batch(key,ReleaseUnavailableInput(keys=[issue_key]))
    if not result['released_keys']:raise HTTPException(409,'Este vínculo está ativo e não pode ser liberado para reimportação.')
    return {'removed':result['removed'],'issue_key':result['released_keys'][0]}

class ReleaseUnavailableInput(BaseModel):
    keys:list[str]=Field(min_length=1,max_length=10000)

@router.post('/projects/{key}/unavailable-links/release')
def release_unavailable_links_batch(key:str,data:ReleaseUnavailableInput):
    """Detach multiple stale Jira links in one reviewed operation."""
    with jira.lock:
        site=jira.client().site;key=key.upper();issue_keys=list(dict.fromkeys(value.strip().upper() for value in data.keys))
        if any(issue_key.rsplit('-',1)[0]!=key for issue_key in issue_keys):raise HTTPException(422,'Uma das tarefas não pertence ao projeto Jira selecionado.')
        with Session(db.engine) as s:
            stale=[];released_keys=[]
            task_links=list(s.scalars(select(JiraLink).where(JiraLink.site==site,JiraLink.issue_key.in_(issue_keys))))
            epic_links=list(s.scalars(select(JiraProjectLink).where(JiraProjectLink.site==site,JiraProjectLink.project_key==key,JiraProjectLink.epic_key.in_(issue_keys))))
            for link in task_links:
                task=s.get(Task,link.task_id);project=s.get(Project,task.project_id) if task else None
                if not task or task.is_archived or not project or project.is_archived:stale.append(link);released_keys.append(link.issue_key)
            for link in epic_links:
                project=s.get(Project,link.project_id)
                if not project or project.is_archived:stale.append(link);released_keys.append(link.epic_key)
            if stale:safety_backup()
            for link in stale:s.delete(link)
            s.commit()
        released_keys=list(dict.fromkeys(released_keys));skipped=[issue_key for issue_key in issue_keys if issue_key not in released_keys]
        record('unlink','success',f'{len(released_keys)} item(ns), {len(stale)} vínculo(s) indisponível(is) liberado(s) para reimportação.')
        return {'removed':len(stale),'released_keys':released_keys,'skipped_keys':skipped}

@router.get('/hours')
def hours():
    site=jira.client().site
    with Session(db.engine) as s:
        links={row.task_id:row for row in s.scalars(select(JiraLink).where(JiraLink.site==site))}
        logs={row.entry_id:row for row in s.scalars(select(JiraWorklog))}
        rows=[]
        for entry in s.scalars(select(Entry).order_by(Entry.created_at.desc())):
            log=logs.get(entry.id);link=links.get(entry.task_id)
            if not link and not (log and log.site==site):continue
            rows.append({**dump(entry),'issue_key':log.issue_key if log else link.issue_key,'state':log.state if log else 'pending','error':log.error if log else '', 'sendable':bool(link and (not log or log.state=='failed'))})
        return rows

class SendInput(BaseModel):
    task_id:int|None=None
    retry_only:bool=False
    entry_ids:list[int]|None=Field(default=None,max_length=10000)

@router.post('/hours/send')
def send_hours(data:SendInput):
    with jira.lock:
        rows=[row for row in hours() if row['sendable'] and row['state'] in (('failed',) if data.retry_only else ('pending','failed')) and (data.task_id is None or row['task_id']==data.task_id) and (data.entry_ids is None or row['id'] in data.entry_ids)]
        sent=0;errors=[]
        for index,row in enumerate(rows):
            error=''
            try:jira.send_entry(row['id']);sent+=1
            except HTTPException as exc:
                error=str(exc.detail);errors.append(f"#{row['id']} · {row['issue_key']}: {error}")
            progress(index+1,len(rows),'Enviando horas Jira…',{'entry_id':row['id'],'issue_key':row['issue_key'],'state':'failed' if error else 'sent','error':error})
        record('hours','error' if errors else 'success',f'{sent} registros enviados; {len(errors)} falhas.')
        return {'sent':sent,'errors':errors}

@router.post('/tasks/{task_id}/status')
def send_status(task_id:int):return {'sent':sync_status(task_id)}

LocalColumn=Literal['todo','doing','waiting','done','planned','active']
class JiraStatusChoice(BaseModel):
    status_id:str=Field(min_length=1,max_length=40)
    column:LocalColumn|None=None

@router.get('/tasks/{task_id}/jira-statuses')
def task_jira_statuses(task_id:int,column:TaskStatus|None=None):
    """Jira statuses the linked issue can take for a column (default: the task's column)."""
    from app.jira_service import task_status_options
    return task_status_options(task_id,column)

@router.put('/tasks/{task_id}/jira-status')
def set_task_jira_status(task_id:int,data:JiraStatusChoice):
    from app.jira_service import choose_task_status
    if data.column and data.column not in ('todo','doing','waiting','done'):raise HTTPException(422,'Coluna inválida para tarefa.')
    return choose_task_status(task_id,data.status_id,data.column)

@router.get('/local-projects/{project_id}/jira-statuses')
def project_jira_statuses(project_id:int,column:ProjectStatus|None=None):
    """Statuses the epic of a project can take for a project status (default: the current one)."""
    from app.jira_service import project_status_options
    return project_status_options(project_id,column)

@router.put('/local-projects/{project_id}/jira-status')
def set_project_jira_status(project_id:int,data:JiraStatusChoice):
    from app.jira_service import choose_project_status
    if data.column and data.column not in ('planned','active','waiting','done'):raise HTTPException(422,'Status de projeto inválido.')
    return choose_project_status(project_id,data.status_id,data.column)

@router.post('/statuses/send')
def send_statuses():
    site=jira.client().site;sent=0;errors=[]
    with jira.lock,Session(db.engine) as s:
        ids=[link.task_id for link in s.scalars(select(JiraLink).where(JiraLink.site==site)) if (task:=s.get(Task,link.task_id)) and not task.is_archived and not s.get(Project,task.project_id).is_archived]
    for index,task_id in enumerate(ids):
        error=''
        try:sent+=bool(sync_status(task_id))
        except HTTPException as exc:
            error=str(exc.detail);errors.append(f'Tarefa #{task_id}: {error}')
        progress(index+1,len(ids),'Sincronizando status Jira…',{'task_id':task_id,'state':'failed' if error else 'sent','error':error})
    # Projects created from epics.
    with Session(db.engine) as s:
        project_ids=[link.project_id for link in s.scalars(select(JiraProjectLink).where(JiraProjectLink.site==site,JiraProjectLink.epic_key!=''))
                     if (project:=s.get(Project,link.project_id)) and not project.is_archived]
    from app.jira_service import sync_project_status
    for project_id in project_ids:
        try:sent+=bool(sync_project_status(project_id))
        except HTTPException as exc:errors.append(f'Projeto #{project_id}: {exc.detail}')
    return {'sent':sent,'errors':errors}

FieldName=Literal['title','status','due_date','estimated_hours','assignee','priority']

class RefreshInput(BaseModel):
    keys:list[str]|None=Field(default=None,max_length=10000)
    fields:list[FieldName]|None=None
    overwrite_conflicts:bool=False

@router.post('/refresh')
def refresh(data:RefreshInput):
    from app.jira_refresh import refresh_linked
    return refresh_linked(data.keys,data.fields,data.overwrite_conflicts)

class KeepInput(BaseModel):
    issue_key:str=Field(min_length=3,max_length=80)
    fields:list[FieldName]=Field(min_length=1)

@router.post('/refresh/keep')
def keep_local_values(data:KeepInput):
    from app.jira_refresh import keep_local
    return keep_local(data.issue_key,data.fields)

@router.get('/logs')
def logs():
    with Session(db.engine) as s:return [dump(row) for row in s.scalars(select(JiraLog).order_by(JiraLog.id.desc()).limit(100))]

class ProjectResolveInput(BaseModel):
    project_id:int=Field(gt=0)
    use:Literal['jira','local']

@router.post('/refresh/project')
def resolve_project_status(data:ProjectResolveInput):
    from app.jira_refresh import resolve_project
    return resolve_project(data.project_id,data.use)
