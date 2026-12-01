import json
from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import database as db
from app.models import Project, Task, Label, TaskDependency, TrashItem
from app.task_rules import dependency_change_creates_cycle
from app.trash_service import DETAILS
from app.backup_files import synchronized_storage

router = APIRouter()


@router.get('/api/trash')
def list_trash():
    with Session(db.engine) as session:
        return [{'id':row.id,'kind':row.kind,'title':row.title,'deleted_at':row.deleted_at,'original_id':row.original_id} for row in session.scalars(select(TrashItem).order_by(TrashItem.deleted_at.desc()))]


@router.post('/api/trash/{item_id}/restore')
def restore_trash(item_id:int):
    warnings=[]
    with Session(db.engine) as session:
        item=session.get(TrashItem,item_id)
        if not item: raise HTTPException(404,'Item da lixeira não encontrado.')
        snapshot=json.loads(item.snapshot)
        model=Task if item.kind=='task' else Project
        if session.get(model,item.original_id): raise HTTPException(409,'Este identificador já está em uso. Não foi substituído nenhum registro.')
        if item.kind=='task':
            project=session.get(Project,snapshot['task']['project_id'])
            if not project or project.is_archived: raise HTTPException(409,'Restaure o projeto desta tarefa antes de recuperá-la.')
        # Older snapshots may hold retired columns (e.g. Runrun.it); keep only current ones.
        known={column.name for column in model.__table__.columns}
        row=model(**{k:v for k,v in snapshot[item.kind].items() if k in known});session.add(row);session.flush()
        if item.kind=='task':
            for key, detail in DETAILS.items():
                for value in snapshot.get(key,[]):
                    if key=='task_labels' and not session.get(Label,value['label_id']):
                        warnings.append('Uma etiqueta removida não pôde ser recuperada.');continue
                    session.add(detail(**{k:v for k,v in value.items() if k!='id'}))
            for value in snapshot.get('task_dependencies',[]):
                source,target=value['task_id'],value['depends_on_id']
                if not session.get(Task,source) or not session.get(Task,target):
                    warnings.append('Uma dependência removida não pôde ser recuperada.');continue
                pairs=[(link.task_id,link.depends_on_id) for link in session.scalars(select(TaskDependency))]
                if (source,target) in pairs: continue
                current=[b for a,b in pairs if a==source]
                if dependency_change_creates_cycle(pairs,source,current+[target]):
                    warnings.append('Uma dependência não foi recuperada porque criaria um ciclo.');continue
                session.add(TaskDependency(task_id=source,depends_on_id=target));session.flush()
        session.delete(item);session.commit()
    return {'ok':True,'warnings':list(dict.fromkeys(warnings))}


@router.delete('/api/trash/{item_id}')
@synchronized_storage
def purge_trash(item_id:int):
    with Session(db.engine) as session:
        item=session.get(TrashItem,item_id)
        if not item: raise HTTPException(404,'Item da lixeira não encontrado.')
        snapshot=json.loads(item.snapshot)
        paths=[]
        for attachment in snapshot.get('attachments',[]):
            path=(db.attachments_dir/attachment['stored_name']).resolve()
            if path.parent!=db.attachments_dir.resolve(): raise HTTPException(422,'Caminho de anexo inválido.')
            paths.append(path)
        session.delete(item);session.commit()
        for path in paths: path.unlink(missing_ok=True)
    return {'ok':True}
