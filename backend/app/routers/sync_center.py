"""Local synchronization overview; reading this page makes no remote calls."""
from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import database as db
from app.models import Task,Project,Entry,JiraLink,JiraWorklog,JiraLog,RunrunIntegrationLog
from app.routers import jira,runrun
router=APIRouter(prefix='/api/sync')

@router.get('/overview')
def overview():
    connection=jira.status();jira_site=connection['site'] if connection['configured'] else None
    with Session(db.engine) as s:
        tasks={row.id:row for row in s.scalars(select(Task))};projects={row.id:row for row in s.scalars(select(Project))}
        links={row.task_id:row for row in s.scalars(select(JiraLink))};logs={row.entry_id:row for row in s.scalars(select(JiraWorklog))}
        rows=[]
        def editable(task):return bool(task and not task.is_archived and (p:=projects.get(task.project_id)) and not p.is_archived)
        entries=list(s.scalars(select(Entry).order_by(Entry.created_at.desc())))
        for entry in entries:
            task=tasks.get(entry.task_id);link=links.get(entry.task_id);log=logs.get(entry.id)
            common={'entry_id':entry.id,'task_id':entry.task_id,'task_title':task.title if task else entry.task_title,'project_name':projects[task.project_id].name if task and task.project_id in projects else 'Projeto indisponível','hours':entry.hours,'created_at':entry.created_at,'note':entry.note,'editable':editable(task),'kind':'hours'}
            if link or log:
                site=log.site if log else link.site
                rows.append({**common,'id':f'jira-hours-{entry.id}','provider':'jira','remote':log.issue_key if log else link.issue_key,'site':site,'state':log.state if log else 'pending','error':log.error if log else '', 'last_attempt':log.checked_at or log.attempted_at if log else '', 'connected':bool(jira_site==site),'sendable':bool(link and jira_site==link.site and (not log or log.state=='failed'))})
            if task and task.runrunit_id:
                rows.append({**common,'id':f'runrun-hours-{entry.id}','provider':'runrun','remote':str(task.runrunit_id),'site':'https://runrun.it','state':'sent' if entry.runrunit_synced_at else 'failed' if entry.runrunit_sync_error else 'pending','error':entry.runrunit_sync_error,'last_attempt':entry.runrunit_sync_attempted_at or '', 'connected':db.credential_store.path.is_file(),'sendable':db.credential_store.path.is_file() and not bool(entry.runrunit_synced_at)})
        for log in logs.values():
            if log.entry_id in {entry.id for entry in entries}:continue
            task=tasks.get(log.task_id)
            rows.append({'id':f'jira-hours-{log.entry_id}','entry_id':log.entry_id,'task_id':log.task_id,'task_title':task.title if task else 'Registro de tarefa removida','project_name':'Histórico preservado','hours':log.requested_seconds/3600,'created_at':log.requested_started,'note':'','editable':False,'kind':'hours','provider':'jira','remote':log.issue_key,'site':log.site,'state':log.state,'error':log.error,'last_attempt':log.checked_at or log.attempted_at,'connected':jira_site==log.site,'sendable':False})
        for task in tasks.values():
            common={'task_id':task.id,'task_title':task.title,'project_name':projects[task.project_id].name if task.project_id in projects else 'Projeto indisponível','created_at':'','kind':'status','editable':editable(task),'hours':0,'note':'','last_attempt':''}
            link=links.get(task.id)
            if link:
                from app.jira_service import preferences
                mapping=preferences(link.site).get('mappings',{}).get(link.project_key or link.issue_key.rsplit('-',1)[0],{})
                target=mapping.get(task.status)
                rows.append({**common,'id':f'jira-status-{task.id}','provider':'jira','remote':link.issue_key,'site':link.site,'state':'failed' if link.status_error else 'sent' if target and target==link.last_status else 'pending','error':link.status_error or ('' if target else 'Mapeamento de status ainda não configurado.'),'connected':jira_site==link.site,'sendable':bool(target and jira_site==link.site and editable(task))})
            if task.runrunit_id:
                rows.append({**common,'id':f'runrun-status-{task.id}','provider':'runrun','remote':str(task.runrunit_id),'site':'https://runrun.it','state':'failed' if task.runrunit_status_error else 'sent' if task.status==task.runrunit_last_synced_status else 'pending','error':task.runrunit_status_error,'connected':db.credential_store.path.is_file(),'sendable':db.credential_store.path.is_file() and editable(task)})
        providers=[]
        for provider,configured,model in [('jira',connection['configured'],JiraLog),('runrun',db.credential_store.path.is_file(),RunrunIntegrationLog)]:
            latest=s.scalar(select(model).order_by(model.id.desc()).limit(1))
            provider_rows=[row for row in rows if row['provider']==provider]
            providers.append({'id':provider,'configured':configured,'last_operation':latest.created_at if latest else '', 'counts':{state:sum(row['state']==state for row in provider_rows) for state in ('pending','failed','uncertain','sent')}})
        return {'providers':providers,'rows':rows}
