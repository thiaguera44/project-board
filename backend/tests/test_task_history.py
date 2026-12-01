import json
from sqlalchemy import select
from sqlalchemy.orm import Session
import unittest
import test_core_flows
import tempfile
from pathlib import Path
from unittest.mock import patch
from app import database as db
from app import main
from app.models import Task
from app.schemas import TaskInput, ProjectInput, ProfileInput, BackupPayload
from app.routers.task_details import task_history


class TaskHistoryTests(unittest.TestCase):
    def setUp(self):
        test_core_flows.CoreFlowsTest.setUp(self)
        self.folder=tempfile.TemporaryDirectory()
        self.files_patch=patch.object(db,'attachments_dir',Path(self.folder.name)/'attachments')
        self.files_patch.start()
        db.attachments_dir.mkdir()
    def tearDown(self):
        self.files_patch.stop()
        self.folder.cleanup()
        test_core_flows.CoreFlowsTest.tearDown(self)

    def test_changes_noop_actor_and_same_title_identity(self):
        main.update_profile(ProfileInput(display_name='Ana'))
        project=main.create_project(ProjectInput(name='Projeto'))
        data=TaskInput(title='Igual',project_id=project['id'],assignee='Ana')
        task=main.create_task(data)
        other=main.create_task(data)
        main.update_task(task['id'],data)
        self.assertEqual(len(task_history(task['id'])),1)
        main.update_task(task['id'],data.model_copy(update={'title':'Novo','estimated_hours':2,'assignee':'Bia','status':'doing'}))
        history=task_history(task['id'])
        self.assertEqual(history[0]['actor'],'Ana')
        changes={item['field']:item for item in history[0]['changes']}
        self.assertEqual(changes['title']['old'],'Igual')
        self.assertEqual(changes['title']['new'],'Novo')
        self.assertEqual(changes['estimated_hours']['new'],2)
        self.assertEqual(len(task_history(other['id'])),1)

    def test_integration_rollback_backup_and_trash_recovery(self):
        project=main.create_project(ProjectInput(name='Projeto'))
        task=main.create_task(TaskInput(title='Teste',project_id=project['id'],assignee='Ana'))
        with Session(self.engine) as session:
            row=session.get(Task,task['id']);row.assignee='Integração';session.commit()
        self.assertEqual(task_history(task['id'])[0]['changes'][0]['field'],'assignee')
        count=len(task_history(task['id']))
        with Session(self.engine) as session:
            row=session.get(Task,task['id']);row.title='Rollback';session.flush();session.rollback()
        self.assertEqual(len(task_history(task['id'])),count)
        backup=main.export_backup()
        main.restore_backup(BackupPayload.model_validate(backup))
        self.assertEqual(len(task_history(task['id'])),count)
        main.delete_task(task['id'])
        from app.routers.trash import list_trash, restore_trash
        restore_trash(list_trash()[0]['id'])
        self.assertGreater(len(task_history(task['id'])),count)

    def test_dependency_changes_and_archive(self):
        project=main.create_project(ProjectInput(name='Projeto'))
        data=TaskInput(title='Teste',project_id=project['id'],assignee='Ana')
        first=main.create_task(data);second=main.create_task(data)
        main.update_task(second['id'],data.model_copy(update={'dependency_ids':[first['id']]}))
        self.assertEqual(task_history(second['id'])[0]['changes'][0]['new'],[first['id']])
        main.archive_task(second['id'])
        self.assertEqual(task_history(second['id'])[0]['changes'][0]['field'],'is_archived')
