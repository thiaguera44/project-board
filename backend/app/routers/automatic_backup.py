from pathlib import Path
from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import Session
from app import database as db
from app.automatic_backup import settings, create_automatic_backup, lock
from app.models import AutomaticBackupSettings
from app.schemas import AutomaticBackupInput

router=APIRouter()


@router.get('/api/backup/automatic')
def get_automatic_backup(): return settings()


@router.put('/api/backup/automatic')
def configure_automatic_backup(data:AutomaticBackupInput):
    directory=data.directory.strip()
    if directory and not Path(directory).is_absolute():
        raise HTTPException(422,'Informe o caminho completo da pasta ou deixe em branco para usar a pasta padrão.')
    with lock, Session(db.engine) as session:
        row=session.get(AutomaticBackupSettings,1) or AutomaticBackupSettings(id=1)
        for key,value in data.model_dump().items(): setattr(row,key,directory if key=='directory' else value)
        session.add(row);session.commit()
    return settings()


@router.post('/api/backup/automatic/run')
def run_automatic_backup():
    try: return create_automatic_backup(force=True)
    except Exception as exc: raise HTTPException(500,'Não foi possível criar o backup automático. '+str(exc)) from exc
