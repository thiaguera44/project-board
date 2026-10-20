import asyncio
import json
import tempfile
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch
from sqlalchemy import create_engine
from app import main, database as db
from app.automatic_backup import create_automatic_backup, settings
from app.routers.automatic_backup import configure_automatic_backup
from app.schemas import AutomaticBackupInput, ProjectInput, TaskInput, BackupPayload


class AutomaticBackupTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.engine=create_engine('sqlite:///:memory:')
        self.patches=[patch.object(db,'engine',self.engine),patch.object(db,'database_path',self.root/'board.db'),patch.object(db,'attachments_dir',self.root/'attachments')]
        for item in self.patches:item.start()
        db.attachments_dir.mkdir()
        self.life=main.lifespan(main.app);asyncio.run(self.life.__aenter__())

    def tearDown(self):
        asyncio.run(self.life.__aexit__(None,None,None))
        for item in self.patches:item.stop()
        self.engine.dispose();self.temp.cleanup()

    def test_enabled_frequency_retention_and_restore(self):
        self.assertEqual(create_automatic_backup()['reason'],'disabled')
        project=main.create_project(ProjectInput(name='Backup'))
        task=main.create_task(TaskInput(title='Preserve',project_id=project['id'],assignee='Tester'))
        configure_automatic_backup(AutomaticBackupInput(enabled=True,retention=2,interval_hours=1))
        now=datetime(2026,10,7,tzinfo=timezone.utc)
        first=create_automatic_backup(now=now)
        self.assertTrue(first['created'])
        self.assertEqual(create_automatic_backup(now=now+timedelta(minutes=30))['reason'],'not_due')
        directory=self.root/'backups';unrelated=directory/'manual.json';unrelated.write_text('keep')
        create_automatic_backup(now=now+timedelta(hours=1))
        last=create_automatic_backup(now=now+timedelta(hours=2))
        self.assertFalse(Path(first['file']).exists());self.assertTrue(unrelated.exists())
        main.delete_task(task['id'])
        main.restore_backup(BackupPayload(**json.loads(Path(last['file']).read_text(encoding='utf-8'))))
        self.assertEqual(main.board()['tasks'][0]['title'],'Preserve')
        self.assertEqual(settings()['last_backup_at'],(now+timedelta(hours=2)).isoformat())

    def test_failed_write_keeps_previous_copy_and_records_error(self):
        first=create_automatic_backup(force=True)
        with patch('app.automatic_backup.json.dump',side_effect=OSError('Disk full')):
            with self.assertRaises(OSError):create_automatic_backup(force=True)
        self.assertTrue(Path(first['file']).exists())
        self.assertEqual(settings()['last_file'],first['file'])
        self.assertIn('Disk full',settings()['last_error'])
        self.assertEqual(list((self.root/'backups').glob('*.tmp')),[])

    def test_custom_directory_is_persisted_and_forced_backup_works_disabled(self):
        destination=self.root/'custom'
        configure_automatic_backup(AutomaticBackupInput(directory=str(destination)))
        result=create_automatic_backup(force=True)
        self.assertEqual(Path(result['file']).parent,destination)
        self.assertFalse(settings()['enabled'])
