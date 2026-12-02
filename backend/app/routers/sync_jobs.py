from typing import Literal
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field
from app import sync_jobs
from app.routers.jira_management import ImportInput,SendInput,RefreshInput
router=APIRouter(prefix='/api/sync/jobs')

class JobInput(BaseModel):
    provider:Literal['jira']
    operation:Literal['import','preview','hours','status','project_status','check','refresh']
    data:dict=Field(default_factory=dict)

@router.post('',status_code=202)
def create_job(data:JobInput):
    values=dict(data.data)
    try:
        if data.provider=='jira':
            if data.operation in ('preview','import'):
                import re
                if not re.fullmatch(r'[A-Z][A-Z0-9_]*',str(values.get('project_key',''))):raise ValueError('Projeto Jira inválido.')
                values={**(ImportInput.model_validate(values).model_dump() if data.operation=='import' else {'include_completed':bool(values.get('include_completed')),'incremental':bool(values.get('incremental',True))}),'project_key':values['project_key']}
            elif data.operation=='refresh':values=RefreshInput.model_validate(values).model_dump()
            elif data.operation=='hours' and not values.get('entry_id'):values=SendInput.model_validate(values).model_dump()
            elif data.operation in ('hours','check'):values={'entry_id':int(values['entry_id'])}
            elif data.operation=='project_status':values={'project_id':int(values['project_id'])}
            else:values={'task_id':int(values['task_id'])} if values.get('task_id') else {}
    except (ValueError,KeyError,TypeError) as exc:raise HTTPException(422,'Dados inválidos para a operação de sincronização.') from exc
    return sync_jobs.start(data.provider,data.operation,values)

@router.get('')
def list_jobs():return sync_jobs.list_jobs()

@router.get('/{job_id}')
def get_job(job_id:str):return sync_jobs.get(job_id)
