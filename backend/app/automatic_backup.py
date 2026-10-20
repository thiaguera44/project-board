"""Automatic JSON backups while the application is running."""
import asyncio
import base64
import json
import os
import re
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
from threading import Lock
from uuid import uuid4
from sqlalchemy.orm import Session
from app import database as db
from app.models import AutomaticBackupSettings
from app.schemas import BackupPayload
from app.serialization import dump

lock=Lock()
OWN_FILE=re.compile(r'^auto-board-\d{8}T\d{12}Z-[0-9a-f]{32}\.json$')


def settings():
    with Session(db.engine) as session:
        row=session.get(AutomaticBackupSettings,1)
        result=dump(row) if row else {'enabled':False,'interval_hours':24,'retention':7,'directory':'','last_backup_at':'','last_file':'','last_error':''}
        result['resolved_directory']=str(Path(result['directory']) if result['directory'] else db.database_path.parent/'backups')
        return result


def create_automatic_backup(force=False,now=None):
    if not lock.acquire(blocking=False): return {'created':False,'reason':'busy'}
    try:
        config=settings();now=now or datetime.now(timezone.utc)
        if not force:
            if not config['enabled']: return {'created':False,'reason':'disabled'}
            if config['last_backup_at'] and now-datetime.fromisoformat(config['last_backup_at'])<timedelta(hours=config['interval_hours']):
                return {'created':False,'reason':'not_due'}
        from app.routers.backup import export_backup
        payload=export_backup()
        validated=BackupPayload.model_validate(payload)
        attachments=validated.attachments+[attachment for item in validated.trash_items for attachment in item.snapshot.attachments]
        if any(len(base64.b64decode(item.content_base64,validate=True))!=item.size for item in attachments):
            raise ValueError('Um anexo está ausente ou incompleto. Nenhuma cópia anterior foi removida.')
        directory=Path(config['resolved_directory']);directory.mkdir(parents=True,exist_ok=True)
        name=f"auto-board-{now.strftime('%Y%m%dT%H%M%S%fZ')}-{uuid4().hex}.json"
        target=directory/name;temporary=None
        try:
            with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=directory,prefix='.auto-board-',suffix='.tmp',delete=False) as file:
                temporary=Path(file.name)
                json.dump(payload,file,ensure_ascii=False)
                file.flush();os.fsync(file.fileno())
            temporary.replace(target)
        finally:
            if temporary: temporary.unlink(missing_ok=True)
        with Session(db.engine) as session:
            row=session.get(AutomaticBackupSettings,1) or AutomaticBackupSettings(id=1)
            row.last_backup_at=now.isoformat();row.last_file=str(target);row.last_error=''
            session.add(row);session.commit()
        copies=sorted((path for path in directory.iterdir() if path.is_file() and not path.is_symlink() and OWN_FILE.fullmatch(path.name)),key=lambda path:(path==target,path.name),reverse=True)
        for path in copies[config['retention']:]: path.unlink()
        return {'created':True,'file':str(target)}
    except Exception as exc:
        with Session(db.engine) as session:
            row=session.get(AutomaticBackupSettings,1) or AutomaticBackupSettings(id=1)
            row.last_error=str(exc)[:1000];session.add(row);session.commit()
        raise
    finally:
        lock.release()


async def backup_loop():
    # Delay gives startup and tests time to finish; overdue backups run within a minute.
    while True:
        await asyncio.sleep(60)
        work=asyncio.create_task(asyncio.to_thread(create_automatic_backup))
        try: await asyncio.shield(work)
        except asyncio.CancelledError:
            await work
            raise
        except Exception: pass  # The error is recorded and shown in the interface.
