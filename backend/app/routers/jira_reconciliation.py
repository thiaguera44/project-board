"""Read remote worklogs before resolving an uncertain submission."""
from datetime import datetime,timezone
import hashlib
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import database as db
from app.models import JiraWorklog,Entry
from app.jira import JiraError
from app.jira_service import record
from app.routers import jira
router=APIRouter(prefix='/api/integrations/jira')

def reference(row):
    for prop in row.get('properties',[]):
        if prop.get('key')=='project-board-reference':return (prop.get('value') or {}).get('reference','')
    return ''

def comment_text(value):
    if isinstance(value,str):return value
    if not isinstance(value,dict):return ''
    return value.get('text','')+''.join(comment_text(child) for child in value.get('content',[]))

def same_payload(log,entry,row):
    seconds=log.requested_seconds or (round(entry.hours*3600) if entry else 0)
    started=log.requested_started or (entry.created_at if entry else '')
    note_hash=log.note_hash or (hashlib.sha256((entry.note or entry.task_title).encode()).hexdigest() if entry else '')
    try:date_matches=datetime.fromisoformat(started)==datetime.fromisoformat(row.get('started',''))
    except ValueError:return False
    return bool(seconds and note_hash and date_matches and row.get('timeSpentSeconds')==seconds and hashlib.sha256(comment_text(row.get('comment')).encode()).hexdigest()==note_hash)

def load(entry_id):
    remote=jira.client()
    with Session(db.engine) as s:
        log=s.get(JiraWorklog,entry_id)
        if not log:raise HTTPException(404,'Envio não encontrado.')
        if log.site!=remote.site:raise HTTPException(409,'Conecte-se ao site Jira deste envio para conferir.')
        if log.state!='uncertain':raise HTTPException(409,'Este registro não tem um envio incerto para conferir.')
        entry=s.get(Entry,entry_id)
        if entry:s.expunge(entry)
        s.expunge(log)
    return remote,log,entry

def resolve(log,worklog_id):
    with Session(db.engine) as s:
        if s.scalar(select(JiraWorklog).where(JiraWorklog.site==log.site,JiraWorklog.worklog_id==str(worklog_id),JiraWorklog.entry_id!=log.entry_id,JiraWorklog.state=='sent')):
            raise HTTPException(409,'Este worklog já está associado a outro registro local.')
        current=s.get(JiraWorklog,log.entry_id)
        current.state='sent';current.worklog_id=str(worklog_id);current.error='';current.checked_at=datetime.now(timezone.utc).isoformat();s.commit()
    record('reconcile','success',f'Registro #{log.entry_id} confirmado no Jira como worklog {worklog_id}.')
    return {'resolved':True,'worklog_id':str(worklog_id),'candidates':[],'message':'Envio confirmado. Nenhuma hora foi enviada novamente.'}

@router.post('/entries/{entry_id}/check')
def check_entry(entry_id:int):
    with jira.lock:
        remote,log,entry=load(entry_id)
        try:rows=remote.worklogs(log.issue_key)
        except JiraError as exc:raise HTTPException(502,str(exc))
        exact=[row for row in rows if log.reference and reference(row)==log.reference and row.get('id')]
        if len(exact)==1:return resolve(log,exact[0]['id'])
        candidates=[{'id':str(row['id']),'seconds':row['timeSpentSeconds'],'started':row['started'],'author':(row.get('author') or {}).get('displayName',''),'note':comment_text(row.get('comment'))} for row in rows if row.get('id') and same_payload(log,entry,row) and (not reference(row) or reference(row)==log.reference)]
        message='Há mais de um registro com a mesma identificação. Confira no Jira.' if len(exact)>1 else 'Não foi encontrado um registro com identificação segura. O reenvio permanece bloqueado.'
        with Session(db.engine) as s:
            current=s.get(JiraWorklog,entry_id);current.checked_at=datetime.now(timezone.utc).isoformat();current.error=message;s.commit()
        return {'resolved':False,'candidates':candidates,'message':message,'site':log.site,'issue_key':log.issue_key}

class ConfirmationInput(BaseModel):
    worklog_id:str=Field(pattern=r'^\d+$',max_length=40)

@router.post('/entries/{entry_id}/confirm')
def confirm_entry(entry_id:int,data:ConfirmationInput):
    with jira.lock:
        remote,log,entry=load(entry_id)
        try:row=remote.worklog(log.issue_key,data.worklog_id)
        except JiraError as exc:raise HTTPException(502,str(exc))
        if str(row.get('id'))!=data.worklog_id or not same_payload(log,entry,row) or (reference(row) and reference(row)!=log.reference):
            raise HTTPException(409,'O worklog não corresponde aos dados deste registro local.')
        return resolve(log,data.worklog_id)
