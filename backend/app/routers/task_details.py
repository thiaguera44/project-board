from app.backup_files import synchronized_storage
"""Task details API routes."""
from datetime import datetime, timezone
import base64
import binascii
from pathlib import Path
from uuid import uuid4
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.models import Attachment, ChecklistItem, Project, Task, TaskComment, TaskActivity
from sqlalchemy import select
import json
from urllib.parse import unquote
from app.schemas import AttachmentInput, ChecklistInput, ChecklistUpdate, CommentInput

from app import database as db
from app.serialization import dump

router = APIRouter()

@router.get('/api/tasks/{task_id}/history')
def task_history(task_id:int):
    with Session(db.engine) as s:
        if not s.get(Task,task_id): raise HTTPException(404,'Tarefa não encontrada')
        return [{**dump(row),'changes':json.loads(row.changes)} for row in s.scalars(
            select(TaskActivity).where(TaskActivity.task_id==task_id).order_by(TaskActivity.id.desc()))]

@router.post('/api/tasks/{task_id}/checklist',status_code=201)
def create_checklist_item(task_id:int,data:ChecklistInput):
    with Session(db.engine) as s:
        task=s.get(Task,task_id)
        project=s.get(Project,task.project_id) if task else None
        if not task or task.is_archived or not project or project.is_archived: raise HTTPException(404,'Tarefa não encontrada')
        row=ChecklistItem(task_id=task_id,title=data.title.strip(),is_done=False,created_at=datetime.now(timezone.utc).isoformat())
        s.add(row); s.commit(); s.refresh(row)
        return dump(row)

@router.put('/api/checklist/{item_id}')
def update_checklist_item(item_id:int,data:ChecklistUpdate):
    with Session(db.engine) as s:
        row=s.get(ChecklistItem,item_id)
        if not row: raise HTTPException(404,'Item do checklist não encontrado')
        row.title=data.title.strip(); row.is_done=data.is_done
        s.commit(); s.refresh(row)
        return dump(row)

@router.delete('/api/checklist/{item_id}')
def delete_checklist_item(item_id:int):
    with Session(db.engine) as s:
        row=s.get(ChecklistItem,item_id)
        if not row: raise HTTPException(404,'Item do checklist não encontrado')
        s.delete(row); s.commit()
        return {'ok':True}

@router.post('/api/tasks/{task_id}/comments',status_code=201)
def create_comment(task_id:int,data:CommentInput):
    with Session(db.engine) as s:
        task=s.get(Task,task_id)
        if not task: raise HTTPException(404,'Tarefa não encontrada')
        row=TaskComment(task_id=task_id,author=data.author.strip(),content=data.content.strip(),created_at=datetime.now(timezone.utc).isoformat())
        s.add(row); s.commit(); s.refresh(row)
        return dump(row)

@router.delete('/api/comments/{comment_id}')
def delete_comment(comment_id:int):
    with Session(db.engine) as s:
        row=s.get(TaskComment,comment_id)
        if not row: raise HTTPException(404,'Comentário não encontrado')
        s.delete(row); s.commit()
        return {'ok':True}

@router.post('/api/tasks/{task_id}/attachments',status_code=201)
@synchronized_storage
def create_attachment(task_id:int,data:AttachmentInput):
    original_name=Path(data.original_name).name.strip()
    if not original_name: raise HTTPException(422,'Nome do arquivo inválido.')
    try: content=base64.b64decode(data.content_base64,validate=True)
    except (ValueError,binascii.Error): raise HTTPException(422,'Conteúdo do arquivo inválido.')
    if not content: raise HTTPException(422,'O arquivo está vazio.')
    if len(content)>20*1024*1024: raise HTTPException(413,'O arquivo ultrapassa o limite de 20 MB.')
    with Session(db.engine) as s:
        if not s.get(Task,task_id): raise HTTPException(404,'Tarefa não encontrada')
        stored_name=f'{uuid4().hex}{Path(original_name).suffix[:20]}'
        row=Attachment(task_id=task_id,original_name=original_name,stored_name=stored_name,size=len(content),created_at=datetime.now(timezone.utc).isoformat())
        (db.attachments_dir/stored_name).write_bytes(content)
        try: s.add(row);s.commit();s.refresh(row)
        except Exception:
            (db.attachments_dir/stored_name).unlink(missing_ok=True);raise
        return dump(row)

MAX_ATTACHMENT=20*1024*1024

@synchronized_storage
def store_uploaded_attachment(task_id:int,original_name:str,temporary:Path,size:int):
    # Under the storage lock, like the other attachment writes (a backup restore swaps the folder).
    with Session(db.engine) as s:
        if not s.get(Task,task_id): raise HTTPException(404,'Tarefa não encontrada')
        stored_name=f'{uuid4().hex}{Path(original_name).suffix[:20]}'
        target=db.attachments_dir/stored_name
        temporary.replace(target)
        row=Attachment(task_id=task_id,original_name=original_name,stored_name=stored_name,size=size,created_at=datetime.now(timezone.utc).isoformat())
        try: s.add(row);s.commit();s.refresh(row)
        except Exception:
            target.unlink(missing_ok=True);raise
        return dump(row)

@router.post('/api/tasks/{task_id}/attachments/upload',status_code=201)
async def upload_attachment(task_id:int,request:Request,name:str=''):
    """Binary upload: the file is the request body and is streamed to disk.

    Unlike the JSON/base64 route (kept for compatibility), the content is not
    inflated by a third nor held whole in memory.
    """
    from starlette.concurrency import run_in_threadpool
    original_name=Path(unquote(name)).name.strip()
    if not original_name: raise HTTPException(422,'Nome do arquivo inválido.')
    declared=request.headers.get('content-length')
    if declared and declared.isdigit() and int(declared)>MAX_ATTACHMENT: raise HTTPException(413,'O arquivo ultrapassa o limite de 20 MB.')
    uploads=db.database_path.parent/'.uploads';uploads.mkdir(exist_ok=True)
    temporary=uploads/f'{uuid4().hex}.part';size=0
    try:
        with temporary.open('wb') as file:
            async for chunk in request.stream():
                size+=len(chunk)
                if size>MAX_ATTACHMENT: raise HTTPException(413,'O arquivo ultrapassa o limite de 20 MB.')
                file.write(chunk)
        if not size: raise HTTPException(422,'O arquivo está vazio.')
        return await run_in_threadpool(store_uploaded_attachment,task_id,original_name,temporary,size)
    finally:
        temporary.unlink(missing_ok=True)

@router.get('/api/attachments/{attachment_id}')
def download_attachment(attachment_id:int):
    with Session(db.engine) as s:
        row=s.get(Attachment,attachment_id)
        if not row: raise HTTPException(404,'Anexo não encontrado')
        path=db.attachments_dir/row.stored_name
        if not path.is_file(): raise HTTPException(404,'Arquivo do anexo não encontrado')
        return FileResponse(path,filename=row.original_name)

@router.delete('/api/attachments/{attachment_id}')
@synchronized_storage
def delete_attachment(attachment_id:int):
    with Session(db.engine) as s:
        row=s.get(Attachment,attachment_id)
        if not row: raise HTTPException(404,'Anexo não encontrado')
        path=db.attachments_dir/row.stored_name;s.delete(row);s.commit();path.unlink(missing_ok=True);return {'ok':True}
