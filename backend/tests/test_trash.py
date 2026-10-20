import asyncio
import base64
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from sqlalchemy import create_engine
from fastapi import HTTPException
from app import main, database as db
from app.schemas import ProjectInput, TaskInput, EntryInput, AttachmentInput, BackupPayload
from app.routers.trash import list_trash, restore_trash, purge_trash


class TrashTests(unittest.TestCase):
    def setUp(self):
        self.engine=create_engine('sqlite:///:memory:')
        self.temp=tempfile.TemporaryDirectory()
        self.engine_patch=patch.object(db,'engine',self.engine);self.engine_patch.start()
        self.files_patch=patch.object(db,'attachments_dir',Path(self.temp.name));self.files_patch.start()
        self.life=main.lifespan(main.app);asyncio.run(self.life.__aenter__())
        self.project=main.create_project(ProjectInput(name='Recovery'))
        self.task=main.create_task(TaskInput(title='Recover me',project_id=self.project['id'],assignee='Tester'))

    def tearDown(self):
        asyncio.run(self.life.__aexit__(None,None,None));self.files_patch.stop();self.engine_patch.stop();self.engine.dispose();self.temp.cleanup()

    def test_recovery_keeps_id_details_files_and_hours_after_backup(self):
        main.create_checklist_item(self.task['id'],main.ChecklistInput(title='Check'))
        main.create_entry(EntryInput(task_id=self.task['id'],hours=1))
        attachment=main.create_attachment(self.task['id'],AttachmentInput(original_name='test.txt',content_base64=base64.b64encode(b'keep').decode()))
        main.delete_task(self.task['id'])
        next_task=main.create_task(TaskInput(title='New',project_id=self.project['id'],assignee='Tester'))
        self.assertGreater(next_task['id'],self.task['id'])
        main.restore_backup(BackupPayload(**main.export_backup()))
        self.assertTrue((db.attachments_dir/attachment['stored_name']).exists())
        restore_trash(list_trash()[0]['id'])
        board=main.board()
        self.assertIn(self.task['id'],[task['id'] for task in board['tasks']])
        self.assertEqual(len(board['checklist_items']),1)
        self.assertEqual(len(board['attachments']),1)
        self.assertEqual(board['entries'][0]['task_id'],self.task['id'])

    def test_restore_project_before_task_and_purge_keeps_hours(self):
        main.create_entry(EntryInput(task_id=self.task['id'],hours=1))
        attachment=main.create_attachment(self.task['id'],AttachmentInput(original_name='test.txt',content_base64='eA=='))
        main.delete_task(self.task['id']);main.delete_project(self.project['id'])
        items=list_trash();task_item=next(row for row in items if row['kind']=='task');project_item=next(row for row in items if row['kind']=='project')
        with self.assertRaises(HTTPException): restore_trash(task_item['id'])
        restore_trash(project_item['id']);purge_trash(task_item['id'])
        self.assertFalse((db.attachments_dir/attachment['stored_name']).exists())
        self.assertEqual(len(main.board()['entries']),1)

    def test_missing_dependency_and_label_report_warnings(self):
        label=main.create_label(main.LabelInput(name='Tag',color='#7399cd'))
        other=main.create_task(TaskInput(title='Dependency',project_id=self.project['id'],assignee='Tester'))
        main.update_task(self.task['id'],TaskInput(title='Recover me',project_id=self.project['id'],assignee='Tester',label_ids=[label['id']],dependency_ids=[other['id']]))
        main.delete_task(self.task['id']);item=list_trash()[0]
        main.delete_label(label['id']);main.delete_task(other['id'])
        self.assertEqual(len(restore_trash(item['id'])['warnings']),2)
