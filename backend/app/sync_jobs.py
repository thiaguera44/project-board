"""Serialized remote jobs with durable outcomes and lightweight live progress."""
import json
import hashlib
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from datetime import datetime,timezone
from threading import RLock
from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import database as db
from app.models import SyncJob,Entry,Task,JiraLink

pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='board-sync')
guard=RLock()
live={}
current=ContextVar('sync_job',default=None)

def connection_identity(provider):
    path=db.jira_credentials.path if provider=='jira' else db.credential_store.path
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ''

def hour_targets(provider,data):
    with Session(db.engine) as s:
        links={link.task_id:link for link in s.scalars(select(JiraLink))}
        tasks={task.id:task for task in s.scalars(select(Task))}
        rows={}
        for entry in s.scalars(select(Entry)):
            if data.get('entry_id') and entry.id!=data['entry_id']:continue
            if data.get('task_id') and entry.task_id!=data['task_id']:continue
            if data.get('entry_ids') is not None and entry.id not in data['entry_ids']:continue
            link=links.get(entry.task_id);task=tasks.get(entry.task_id)
            target=f'{link.site}/{link.issue_key}' if provider=='jira' and link else str(task.runrunit_id) if provider=='runrun' and task and task.runrunit_id else ''
            if target:rows[str(entry.id)]=[entry.task_id,target,entry.hours,entry.created_at,entry.note]
        return rows

def persist(job):
    with Session(db.engine) as s:
        row=s.get(SyncJob,job['id']) or SyncJob(id=job['id']);row.content=json.dumps(job,ensure_ascii=False);s.add(row);s.commit()
        # Retain a bounded recent history; active work is never removed.
        rows=list(s.scalars(select(SyncJob)))
        completed=sorted((row for row in rows if json.loads(row.content)['state'] not in ('queued','running')),key=lambda row:json.loads(row.content)['created_at'],reverse=True)
        for old in completed[100:]:s.delete(old)
        s.commit()

def progress(done,total,message,item=None):
    job_id=current.get()
    if not job_id:return
    with guard:
        job=live[job_id];job.update(done=done,total=total,message=message)
        if item is not None:job['items'].append(item)

def dispatch(provider,operation,data):
    from app.routers import jira,jira_management as jm,jira_reconciliation as jr,runrun
    from app.schemas import RunrunImportInput,RunrunPreviewInput
    if provider=='jira':
        if operation=='preview':return jm.preview(data['project_key'],data.get('include_completed',False),data.get('incremental',True))
        if operation=='import':return jm.import_issues(data['project_key'],jm.ImportInput.model_validate(data))
        if operation=='hours':return jira.send_entry(data['entry_id']) if data.get('entry_id') else jm.send_hours(jm.SendInput.model_validate(data))
        if operation=='status':
            if data.get('automatic'):
                from app.jira_service import sync_status
                return {'sent':bool(sync_status(data['task_id'],True))}
            return jm.send_status(data['task_id']) if data.get('task_id') else jm.send_statuses()
        if operation=='check':return jr.check_entry(data['entry_id'])
    else:
        if operation=='preview':return runrun.preview_runrun_board(RunrunPreviewInput.model_validate(data))
        if operation=='import':return runrun.import_runrun_board(RunrunImportInput.model_validate(data))
        if operation=='hours':return runrun.send_runrun_hours(data.get('task_id'),data.get('retry_only',False),data.get('entry_ids'))
        if operation=='status':return {'sent':int(runrun.sync_one_runrun_status(data['task_id']))} if data.get('task_id') else runrun.sync_runrun_statuses()
    raise HTTPException(422,'Operação de sincronização inválida.')

def execute(job_id):
    with guard:
        job=live[job_id];job.update(state='running',started_at=datetime.now(timezone.utc).isoformat(),message='Consultando a integração…')
    token=current.set(job_id)
    try:
        persist(job)
        if job.get('connection','')!=connection_identity(job['provider']):raise HTTPException(409,'A conexão foi alterada. Revise o destino e inicie novamente.')
        if job['operation']=='hours' and job.get('targets')!=hour_targets(job['provider'],job['data']):raise HTTPException(409,'Os registros ou vínculos foram alterados enquanto aguardavam. Revise a seleção antes de enviar.')
        result=dispatch(job['provider'],job['operation'],job['data'])
        job.update(state='partial' if isinstance(result,dict) and (result.get('errors') or result.get('skipped') or result.get('failed')) else 'success',result=result,message='Operação concluída.')
    except Exception as exc:
        job.update(state='failed',error=str(exc.detail) if isinstance(exc,HTTPException) else 'Não foi possível concluir a operação. Consulte o histórico da integração.',message='Operação interrompida.')
    finally:
        current.reset(token)
        with guard:
            job['finished_at']=datetime.now(timezone.utc).isoformat()
            try:persist(job)
            finally:live.pop(job_id,None)

def start(provider,operation,data):
    with guard:
        data=dict(data);targets=hour_targets(provider,data) if operation=='hours' else None
        if operation=='hours' and not data.get('entry_id'):data['entry_ids']=[int(identifier) for identifier in targets]
        if len(live)>=10:raise HTTPException(409,'Há muitas operações na fila. Aguarde as atuais.')
        if any(j['provider']==provider and j['operation']==operation and j['data']==data for j in live.values()):raise HTTPException(409,'Esta operação já está na fila ou em andamento.')
        job={'id':str(uuid4()),'provider':provider,'operation':operation,'data':data,'connection':connection_identity(provider),'targets':targets,'state':'queued','created_at':datetime.now(timezone.utc).isoformat(),'started_at':'','finished_at':'','done':0,'total':0,'message':'Aguardando na fila…','items':[],'result':None,'error':''}
        persist(job);live[job['id']]=job
        pool.submit(execute,job['id'])
        return public(job)

def public(job):
    return json.loads(json.dumps({k:v for k,v in job.items() if k not in ('data','targets','connection')}))

def get(job_id):
    with guard:
        if job_id in live:return public(live[job_id])
        with Session(db.engine) as s:
            row=s.get(SyncJob,job_id)
            if not row:raise HTTPException(404,'Operação não encontrada.')
            job=json.loads(row.content)
        return public(job)

def list_jobs():
    with Session(db.engine) as s:ids=[row.id for row in s.scalars(select(SyncJob))]
    return sorted([get(job_id) for job_id in ids],key=lambda j:j['created_at'],reverse=True)[:30]

def recover_interrupted():
    with Session(db.engine) as s:
        for row in s.scalars(select(SyncJob)):
            job=json.loads(row.content)
            if job['state'] in ('queued','running'):
                job.update(state='failed',message='O aplicativo foi fechado durante esta operação.',error='Confira os envios antes de iniciar outra operação.',finished_at=datetime.now(timezone.utc).isoformat());row.content=json.dumps(job)
        s.commit()

def active():
    with guard:return bool(live)
