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

@router.get('/projects/{key}/statuses')
def statuses(key:str):return query(lambda remote:remote.project_statuses(key.upper()))

@router.get('/preferences')
def get_preferences():return preferences(jira.client().site)

class Mapping(BaseModel):
    todo:str='';doing:str='';waiting:str='';done:str='';enabled:bool=False
class PreferencesInput(BaseModel):
    auto_sync_hours:bool=False
    fallback_assignee:str=Field(default='',max_length=120)
    mappings:dict[str,Mapping]=Field(default_factory=dict,max_length=500)

@router.put('/preferences')
def put_preferences(data:PreferencesInput):
    with jira.lock:
        remote=jira.client()
        for key,mapping in data.mappings.items():
            ids={str(row['id']) for row in query(lambda client:client.project_statuses(key))}
            if any(value and value not in ids for name,value in mapping.model_dump().items() if name!='enabled'):
                raise HTTPException(422,'Um dos status não pertence ao projeto Jira selecionado.')
            if mapping.enabled and not all(mapping.model_dump()[name] for name in ('todo','doing','waiting','done')):
                raise HTTPException(422,'Defina os quatro destinos antes de ativar a sincronização automática.')
        return save_preferences(remote.site,{**preferences(remote.site),**data.model_dump()})

def review(session,remote,issue,settings):
    values=issue_values(issue,settings)
    links=list(session.scalars(select(JiraLink).where(JiraLink.site==remote.site,JiraLink.issue_key==issue['key'])))
    imported=next((link for link in links if link.origin=='imported'),None)
    task=session.get(Task,imported.task_id) if imported else None
    previous=json.loads(imported.snapshot) if imported else {}
    changes=[];conflicts=[]
    for field,value in values.items():
        if task and getattr(task,field)!=value:
            changes.append(field)
            if field in previous and getattr(task,field)!=previous[field] and value!=previous[field]:conflicts.append(field)
    unavailable=bool(imported and (not task or task.is_archived or not session.get(Project,task.project_id) or session.get(Project,task.project_id).is_archived))
    return {'key':issue['key'],'values':values,'task_id':task.id if task else None,'local':{field:getattr(task,field) for field in FIELDS} if task else None,'kind':'updated' if task and (not previous or any(values[field]!=previous.get(field) for field in FIELDS)) else 'unchanged' if task else 'new','changes':changes,'conflicts':conflicts,'unavailable':unavailable,'linked_count':len(links),'remote_status':(issue['fields'].get('status') or {}).get('name','')}

@router.get('/projects/{key}/preview')
def preview(key:str,include_completed:bool=False,incremental:bool=True):
    with jira.lock:
        remote=jira.client();settings=preferences(remote.site)
        issues=query(lambda client:client.search(key.upper()))
        with Session(db.engine) as s:
            rows=[review(s,remote,issue,settings) for issue in issues]
        if not include_completed:rows=[row for row in rows if row['values']['status']!='done']
        if incremental:rows=[row for row in rows if row['kind']!='unchanged']
        return rows

class ImportInput(BaseModel):
    keys:list[str]=Field(min_length=1,max_length=10000)
    fields:list[Literal['title','status','due_date','estimated_hours','assignee','priority']]=Field(default_factory=lambda:list(FIELDS),min_length=1)
    overwrite_conflicts:bool=False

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

@router.post('/projects/{key}/import')
def import_issues(key:str,data:ImportInput):
    with jira.lock:
        remote=jira.client();key=key.upper();settings=preferences(remote.site)
        issues=[];keys=list(dict.fromkeys(data.keys))
        for index,issue_key in enumerate(keys):
            issues.append(query(lambda client:client.issue(issue_key.upper())))
            progress(index+1,len(keys)*2,'Consultando tarefas Jira…')
        if any(issue['key'].rsplit('-',1)[0]!=key for issue in issues):raise HTTPException(422,'Selecione somente tarefas deste projeto.')
        backup=safety_backup();created=updated=0;skipped=[]
        with Session(db.engine) as s:
            project_link=s.scalar(select(JiraProjectLink).where(JiraProjectLink.site==remote.site,JiraProjectLink.project_key==key))
            project=s.get(Project,project_link.project_id) if project_link else None
            if project_link and (not project or project.is_archived):raise HTTPException(409,'Restaure o projeto local antes de importar novamente.')
            if not project:
                project=Project(name=(issues[0]['fields'].get('project') or {}).get('name',key),description=f'Importado do Jira: {key}')
                s.add(project);s.flush();s.add(JiraProjectLink(site=remote.site,project_key=key,project_id=project.id))
            for index,issue in enumerate(issues):
                progress(len(issues)+index+1,len(issues)*2,'Preparando alterações locais…', {'issue_key':issue['key'],'state':'Preparada'})
                row=review(s,remote,issue,settings);values=row['values']
                if row['unavailable']:
                    skipped.append(f"{row['key']}: restaure a tarefa local antes de reimportar.");continue
                task=s.get(Task,row['task_id']) if row['task_id'] else None
                fields=[field for field in data.fields if data.overwrite_conflicts or field not in row['conflicts']]
                if task:
                    previous=json.loads(s.get(JiraLink,task.id).snapshot)
                    fields=[field for field in fields if data.overwrite_conflicts or field not in previous or values[field]!=previous[field] or getattr(task,field)==values[field]]
                    if 'status' in fields and values['status']=='done' and task.status!='done':
                        dependencies=list(s.scalars(select(TaskDependency).where(TaskDependency.task_id==task.id)))
                        if task.recurrence!='none' or any(s.get(Task,d.depends_on_id).status!='done' for d in dependencies):
                            fields.remove('status');skipped.append(f"{row['key']}: conclua localmente para respeitar dependências e recorrência.")
                    if 'due_date' in fields and task.recurrence!='none' and (not values['due_date'] or task.recurrence_end and values['due_date']>task.recurrence_end):
                        fields.remove('due_date');skipped.append(f"{row['key']}: prazo incompatível com a recorrência local.")
                    changed=any(getattr(task,field)!=values[field] for field in fields)
                    for field in fields:setattr(task,field,values[field])
                    if changed:updated+=1
                    link=s.get(JiraLink,task.id);snapshot=json.loads(link.snapshot)
                else:
                    task=Task(project_id=project.id,**values);s.add(task);s.flush();created+=1
                    link=JiraLink(task_id=task.id,site=remote.site,issue_key=issue['key'],origin='imported',summary=values['title'],project_key=key)
                    snapshot=dict(values);s.add(link)
                for field in fields:snapshot[field]=values[field]
                link.snapshot=json.dumps(snapshot);link.summary=values['title']
                if row['conflicts'] and not data.overwrite_conflicts:skipped.append(f"{row['key']}: alterações locais preservadas em {', '.join(row['conflicts'])}.")
            s.commit()
        record('import','success',f'{key}: {created} tarefas criadas, {updated} atualizadas.')
        return {'created':created,'updated':updated,'skipped':skipped,'backup_created':bool(backup)}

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
            project_ids={task.project_id for task in tasks}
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
    return {'sent':sent,'errors':errors}

@router.get('/logs')
def logs():
    with Session(db.engine) as s:return [dump(row) for row in s.scalars(select(JiraLog).order_by(JiraLog.id.desc()).limit(100))]
