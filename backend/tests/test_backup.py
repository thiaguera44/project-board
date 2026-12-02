from app.schemas import ProjectInput, TaskInput
from app.models import Project
from app.models import Task
import asyncio
import base64
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import date
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine

from app import main, database as db


class BackupTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite:///:memory:', connect_args={'check_same_thread': False})
        self.engine_patch = patch.object(db, 'engine', self.engine)
        self.engine_patch.start()
        self.files = TemporaryDirectory()
        self.attachments = Path(self.files.name) / 'attachments'
        self.attachments.mkdir()
        self.files_patch = patch.object(db, 'attachments_dir', self.attachments)
        self.files_patch.start()
        self.lifespan = main.lifespan(main.app)
        asyncio.run(self.lifespan.__aenter__())

    def tearDown(self):
        asyncio.run(self.lifespan.__aexit__(None, None, None))
        self.engine_patch.stop()
        self.engine.dispose()
        self.files_patch.stop()
        self.files.cleanup()

    def test_failed_file_preparation_preserves_database_and_files(self):
        project = main.create_project(ProjectInput(name='Preservado'))
        task = main.create_task(TaskInput(title='Anexo', project_id=project['id'], assignee='Ana'))
        main.create_attachment(task['id'], main.AttachmentInput(original_name='teste.txt', content_base64=base64.b64encode(b'conteudo').decode()))
        (self.attachments / 'original.txt').write_bytes(b'original')
        backup = main.export_backup()
        backup['projects'][0]['name'] = 'Novo'
        with patch('app.backup_files.Path.write_bytes', side_effect=OSError('Disco cheio')):
            with self.assertRaises(OSError):
                main.restore_backup(main.BackupPayload.model_validate(backup))
        self.assertEqual(main.board()['projects'][0]['name'], 'Preservado')
        self.assertEqual((self.attachments / 'original.txt').read_bytes(), b'original')

    def test_failed_database_commit_restores_previous_files(self):
        main.create_project(ProjectInput(name='Preservado'))
        (self.attachments / 'original.txt').write_bytes(b'original')
        backup = main.export_backup()
        backup['projects'][0]['name'] = 'Novo'
        with patch('app.routers.backup.Session.commit', side_effect=RuntimeError('Falha no banco')):
            with self.assertRaises(RuntimeError):
                main.restore_backup(main.BackupPayload.model_validate(backup))
        self.assertEqual(main.board()['projects'][0]['name'], 'Preservado')
        self.assertEqual((self.attachments / 'original.txt').read_bytes(), b'original')

    def test_export_and_restore_complete_backup(self):
        main.update_profile(main.ProfileInput(display_name='Ana'))
        main.update_settings(main.SettingsInput(board_name='Equipe', theme='roxo', appearance='dark'))
        project = main.create_project(ProjectInput(name='Aplicativo', description='Descrição'))
        label = main.create_label(main.LabelInput(name='Cliente', color='#7399cd'))
        task = main.create_task(TaskInput(
            title='Criar backup', project_id=project['id'], status='doing', priority='high',
            assignee='Ana', due_date=date(2026, 10, 10), estimated_hours=3, label_ids=[label['id']],
        ))
        dependent = main.create_task(TaskInput(
            title='Publicar backup', project_id=project['id'], assignee='Ana', dependency_ids=[task['id']],
        ))
        main.create_entry(main.EntryInput(task_id=task['id'], hours=1.5, note='Primeira etapa'))
        item = main.create_checklist_item(task['id'], main.ChecklistInput(title='Revisar conteúdo'))
        main.update_checklist_item(item['id'], main.ChecklistUpdate(title=item['title'], is_done=True))
        main.create_comment(task['id'], main.CommentInput(author='Ana', content='Aprovado para entrega'))
        main.start_timer(main.TimerInput(task_id=task['id']))
        backup = main.export_backup()

        main.update_profile(main.ProfileInput(display_name='Alterado'))
        main.update_settings(main.SettingsInput(board_name='Outro', theme='azul', appearance='light'))
        main.discard_timer(task['id'])

        restored = main.restore_backup(main.BackupPayload.model_validate(backup))

        self.assertEqual(restored, {'ok': True, 'projects': 1, 'tasks': 2, 'entries': 1, 'checklist_items': 1})
        self.assertEqual(main.get_profile(), {'display_name': 'Ana'})
        self.assertEqual(main.get_settings(), {'board_name': 'João RunIt', 'theme': 'roxo', 'appearance': 'dark', 'notifications_enabled': True, 'wip_limit': 0, 'timer_reminder_hours': 3})
        board = main.board()
        self.assertEqual(board['projects'][0]['name'], 'Aplicativo')
        self.assertEqual(board['tasks'][0]['title'], 'Criar backup')
        self.assertEqual(board['labels'][0]['name'], 'Cliente')
        self.assertEqual(board['tasks'][0]['label_ids'], [label['id']])
        self.assertEqual(board['tasks'][1]['id'], dependent['id'])
        self.assertEqual(board['tasks'][1]['dependency_ids'], [task['id']])
        self.assertEqual(board['entries'][0]['note'], 'Primeira etapa')
        self.assertEqual(board['checklist_items'][0]['title'], 'Revisar conteúdo')
        self.assertTrue(board['checklist_items'][0]['is_done'])
        self.assertEqual(board['comments'][0]['content'], 'Aprovado para entrega')
        self.assertEqual(board['active_timers'][0]['task_id'], task['id'])

    def test_rejects_task_with_missing_project_without_replacing_data(self):
        existing = main.create_project(ProjectInput(name='Preservado'))
        backup = main.export_backup()
        backup['tasks'] = [{
            'id': 1, 'title': 'Órfã', 'project_id': 999, 'status': 'todo', 'priority': 'medium',
            'assignee': 'Ana', 'due_date': '', 'estimated_hours': 0,
        }]

        with self.assertRaises(HTTPException) as raised:
            main.restore_backup(main.BackupPayload.model_validate(backup))

        self.assertEqual(raised.exception.status_code, 422)
        self.assertEqual(main.board()['projects'][0]['id'], existing['id'])


if __name__ == '__main__':
    unittest.main()
