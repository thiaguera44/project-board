"""Labels API routes."""
from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Label, TaskLabel
from app.schemas import LabelInput

from app import database as db
from app.serialization import dump

router = APIRouter()

def save_label(data,label_id=None):
    with Session(db.engine) as s:
        row=s.get(Label,label_id) if label_id else Label()
        if row is None: raise HTTPException(404,'Etiqueta não encontrada')
        name=data.name.strip()
        duplicate=s.scalar(select(Label).where(Label.name==name,Label.id!=label_id if label_id else True))
        if duplicate: raise HTTPException(409,'Já existe uma etiqueta com este nome.')
        row.name=name; row.color=data.color.lower(); s.add(row); s.commit(); s.refresh(row)
        return dump(row)

@router.post('/api/labels',status_code=201)
def create_label(data:LabelInput): return save_label(data)

@router.put('/api/labels/{label_id}')
def update_label(label_id:int,data:LabelInput): return save_label(data,label_id)

@router.delete('/api/labels/{label_id}')
def delete_label(label_id:int):
    with Session(db.engine) as s:
        row=s.get(Label,label_id)
        if not row: raise HTTPException(404,'Etiqueta não encontrada')
        for link in s.scalars(select(TaskLabel).where(TaskLabel.label_id==label_id)):
            s.delete(link)
        s.flush()
        s.delete(row); s.commit()
        return {'ok':True}
