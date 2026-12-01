from datetime import datetime,timezone
from threading import RLock
from uuid import uuid4
import hashlib
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import database as db
from app.jira import JiraClient,JiraError,normalize_site
from app.models import JiraLink,JiraWorklog,Task,Entry
from app.serialization import dump
from app.task_history import record_links

router=APIRouter(prefix='/api/integrations/jira')
lock=RLock()
class ConnectionInput(BaseModel):
    site:str=Field(max_length=300)
    email:str=Field(min_length=3,max_length=200)
    token:str=Field(min_length=1,max_length=2000)
class LinkInput(BaseModel):
    issue_key:str=Field(min_length=3,max_length=80)

def client():
    try: connection=db.jira_credentials.connection()
    except Exception: raise HTTPException(409,'Não foi possível ler a conexão do Jira. Configure novamente.')
    if not connection: raise HTTPException(409,'Configure a conexão com o Jira primeiro.')
    return JiraClient(**connection)

@router.get('')
def status():
    try: connection=db.jira_credentials.connection()
    except Exception: connection=None
    return {'configured':bool(connection),'site':connection['site'] if connection else 'https://ionsistemas.atlassian.net','email':connection['email'] if connection else ''}

@router.put('')
def configure(data:ConnectionInput):
    with lock:
        try:
            site=normalize_site(data.site)
            if not data.email.strip() or not data.token.strip():
                raise ValueError('Informe o e-mail e o token de API.')
            identity=JiraClient(site,data.email.strip(),data.token.strip()).test()
            db.jira_credentials.save_connection(site,data.email,data.token)
            from app.jira_service import preferences,save_preferences
            save_preferences(site,{**preferences(site),'account_id':identity.get('accountId',''),'account_name':identity.get('displayName','')})
        except (JiraError,ValueError) as exc: raise HTTPException(502,str(exc))
        return {**status(),'display_name':identity.get('displayName','')}

@router.delete('')
def disconnect():
    with lock: db.jira_credentials.path.unlink(missing_ok=True)
    return {'ok':True}

@router.get('/tasks/{task_id}')
def task_status(task_id:int):
    with Session(db.engine) as s:
        if not s.get(Task,task_id): raise HTTPException(404,'Tarefa não encontrada')
        link=s.get(JiraLink,task_id)
        logs=list(s.scalars(select(JiraWorklog).where(JiraWorklog.task_id==task_id).order_by(JiraWorklog.entry_id.desc())))
        sent={row.entry_id for row in logs if row.state!='failed'}
        pending=[dump(row) for row in s.scalars(select(Entry).where(Entry.task_id==task_id)) if row.id not in sent]
        return {'link':dump(link) if link else None,'records':[dump(row) for row in logs],'pending':pending}

@router.put('/tasks/{task_id}/link')
def link_task(task_id:int,data:LinkInput):
    with lock:
        remote=client()
        key=data.issue_key.strip().upper()
        try: issue=remote.issue(key)
        except JiraError as exc: raise HTTPException(502,str(exc))
        with Session(db.engine) as s:
            task=s.get(Task,task_id)
            if not task: raise HTTPException(404,'Tarefa não encontrada')
            row=s.get(JiraLink,task_id) or JiraLink(task_id=task_id)
            old=f'{row.site} {row.issue_key}' if row.site else ''
            row.site=remote.site;row.issue_key=issue['key'];row.summary=issue['fields']['summary']
            row.project_key=issue['key'].rsplit('-',1)[0]
            if old and old!=f'{row.site} {row.issue_key}':row.origin='linked';row.snapshot='{}';row.last_status='';row.status_error=''
            record_links(s,task,'jira_link',old,f'{row.site} {row.issue_key}')
            s.add(row);s.commit()
        return task_status(task_id)

@router.delete('/tasks/{task_id}/link')
def unlink_task(task_id:int):
    with lock,Session(db.engine) as s:
        row=s.get(JiraLink,task_id)
        if row:
            task=s.get(Task,task_id)
            if task: record_links(s,task,'jira_link',f'{row.site} {row.issue_key}','')
            s.delete(row);s.commit()
    return {'ok':True}

@router.post('/entries/{entry_id}/send')
def send_entry(entry_id:int):
    with lock:
        remote=client()
        with Session(db.engine) as s:
            entry=s.get(Entry,entry_id)
            if not entry: raise HTTPException(404,'Registro de horas não encontrado')
            link=s.get(JiraLink,entry.task_id)
            if not link or link.site!=remote.site: raise HTTPException(409,'Vincule a tarefa ao Jira configurado antes de enviar.')
            previous=s.get(JiraWorklog,entry_id)
            if previous and previous.state!='failed': raise HTTPException(409,'Este envio já foi realizado ou precisa ser conferido no Jira. Não será repetido.')
            # Timer entries carry the real session start; manual ones keep the registered moment.
            moment=entry.started_at or entry.created_at
            started=datetime.fromisoformat(moment).strftime('%Y-%m-%dT%H:%M:%S.000%z')
            if not datetime.fromisoformat(moment).tzinfo: started+=' +0000'.strip()
            key=link.issue_key;seconds=round(entry.hours*3600)
            if seconds<1: raise HTTPException(422,'O tempo deve corresponder a pelo menos um segundo.')
            note=entry.note or entry.task_title
            log=previous or JiraWorklog(entry_id=entry_id,task_id=entry.task_id,site=link.site,issue_key=key)
            log.task_id=entry.task_id;log.site=link.site;log.issue_key=key
            log.reference=log.reference or str(uuid4())
            log.requested_seconds=seconds;log.requested_started=started;log.note_hash=hashlib.sha256(note.encode()).hexdigest()
            reference=log.reference
            log.state='uncertain';log.error='Envio iniciado. Se houver interrupção, confira o Jira antes de repetir.'
            log.attempted_at=datetime.now(timezone.utc).isoformat()
            s.add(log);s.commit()
        try:
            result=remote.add_worklog(key,seconds,started,note,reference=reference)
            if not result.get('id'): raise JiraError('Resposta sem identificador de registro. Confira o Jira.')
        except JiraError as exc:
            with Session(db.engine) as s:
                log=s.get(JiraWorklog,entry_id);log.state='failed' if exc.rejected else 'uncertain';log.error=str(exc);s.commit()
            from app.jira_service import record
            record('hours','error',f'Registro #{entry_id} · {key}: {exc}')
            raise HTTPException(502,str(exc))
        with Session(db.engine) as s:
            log=s.get(JiraWorklog,entry_id);log.state='sent';log.worklog_id=str(result['id']);log.error='';s.commit()
        from app.jira_service import record
        record('hours','success',f'Registro #{entry_id} enviado para {key}.')
        return {'sent':True,'worklog_id':str(result['id'])}
