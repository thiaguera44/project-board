from app.schemas import EntryInput
from app.models import Entry, ActiveTimer, JiraProjectLink, TrashItem
from app.schemas import ProjectInput, TaskInput
from app.models import History
from app.models import Project
from app.models import Task
import asyncio
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app import main, database as db


class DeletionFlowsTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite:///:memory:', connect_args={'check_same_thread': False})
        self.engine_patch = patch.object(db, 'engine', self.engine)
        self.engine_patch.start()
        self.lifespan = main.lifespan(main.app)
        asyncio.run(self.lifespan.__aenter__())

    def tearDown(self):
        asyncio.run(self.lifespan.__aexit__(None, None, None))
        self.engine_patch.stop()
        self.engine.dispose()

    def assert_http_error(self, status_code, action):
        with self.assertRaises(HTTPException) as raised:
            action()
        self.assertEqual(raised.exception.status_code, status_code)

    def create_project_and_task(self):
        project = main.create_project(ProjectInput(name='Projeto protegido'))
        task = main.create_task(TaskInput(
            title='Tarefa vinculada',
            project_id=project['id'],
            assignee='Pessoa',
        ))
        return project, task

    def test_project_with_tasks_is_protected_until_task_is_removed(self):
        project, task = self.create_project_and_task()

        self.assert_http_error(409, lambda: main.delete_project(project['id']))
        with Session(self.engine) as session:
            self.assertIsNotNone(session.get(Project, project['id']))
            self.assertIsNotNone(session.get(Task, task['id']))

        self.assertEqual(main.delete_task(task['id']), {'ok': True})
        self.assertEqual(main.delete_project(project['id']), {'ok': True})
        with Session(self.engine) as session:
            self.assertIsNone(session.get(Project, project['id']))
            self.assertIsNone(session.get(Task, task['id']))

    def test_bulk_remove_tasks_keeps_project_and_is_recoverable(self):
        project,first=self.create_project_and_task()
        second=main.create_task(TaskInput(title='Outra tarefa',project_id=project['id'],assignee='Pessoa'))
        result=main.delete_project_tasks(project['id'])
        self.assertEqual(result['tasks_removed'],2)
        with Session(self.engine) as session:
            self.assertIsNotNone(session.get(Project,project['id']))
            self.assertIsNone(session.get(Task,first['id']));self.assertIsNone(session.get(Task,second['id']))
            self.assertEqual(len(list(session.scalars(select(TrashItem).where(TrashItem.kind=='task')))),2)

    def test_delete_project_with_tasks_removes_jira_project_mapping(self):
        project,task=self.create_project_and_task()
        with Session(self.engine) as session:
            session.add(JiraProjectLink(site='https://example.atlassian.net',project_key='ION',project_id=project['id'],epic_key='ION-100'));session.commit()
        result=main.delete_project_with_tasks(project['id'])
        self.assertEqual(result['tasks_removed'],1)
        with Session(self.engine) as session:
            self.assertIsNone(session.get(Project,project['id']));self.assertIsNone(session.get(Task,task['id']))
            self.assertIsNone(session.scalar(select(JiraProjectLink).where(JiraProjectLink.project_id==project['id'])))
            self.assertEqual(len(list(session.scalars(select(TrashItem)))),2)

    def test_bulk_removal_is_blocked_by_active_timer(self):
        project,task=self.create_project_and_task();main.start_timer(main.TimerInput(task_id=task['id']))
        self.assert_http_error(409,lambda:main.delete_project_tasks(project['id']))
        self.assert_http_error(409,lambda:main.delete_project_with_tasks(project['id']))

    def test_task_with_active_timer_is_protected(self):
        _, task = self.create_project_and_task()
        main.start_timer(main.TimerInput(task_id=task['id']))

        self.assert_http_error(409, lambda: main.delete_task(task['id']))
        with Session(self.engine) as session:
            self.assertIsNotNone(session.get(Task, task['id']))
            self.assertIsNotNone(session.scalar(
                select(ActiveTimer).where(ActiveTimer.task_id == task['id'])
            ))

        main.discard_timer(task['id'])
        self.assertEqual(main.delete_task(task['id']), {'ok': True})

    def test_archive_and_restore_project_preserves_its_tasks(self):
        project, task = self.create_project_and_task()

        self.assertEqual(main.archive_project(project['id']), {'ok': True})
        board = main.board()
        self.assertEqual(board['projects'], [])
        self.assertEqual(board['tasks'], [])
        self.assertEqual(board['archived_projects'][0]['id'], project['id'])

        self.assertEqual(main.restore_project(project['id']), {'ok': True})
        board = main.board()
        self.assertEqual(board['projects'][0]['id'], project['id'])
        self.assertEqual(board['tasks'][0]['id'], task['id'])

    def test_archive_and_restore_task_preserves_project(self):
        project, task = self.create_project_and_task()

        self.assertEqual(main.archive_task(task['id']), {'ok': True})
        board = main.board()
        self.assertEqual(board['projects'][0]['id'], project['id'])
        self.assertEqual(board['tasks'], [])
        self.assertEqual(board['archived_tasks'][0]['id'], task['id'])

        self.assertEqual(main.restore_task(task['id']), {'ok': True})
        self.assertEqual(main.board()['tasks'][0]['id'], task['id'])

    def test_checklist_can_be_completed_and_is_removed_with_task(self):
        _, task = self.create_project_and_task()
        item = main.create_checklist_item(task['id'], main.ChecklistInput(title='  Validar entrega  '))
        self.assertEqual(item['title'], 'Validar entrega')

        item = main.update_checklist_item(
            item['id'], main.ChecklistUpdate(title=item['title'], is_done=True)
        )
        self.assertTrue(item['is_done'])
        self.assertEqual(main.board()['checklist_items'][0]['task_id'], task['id'])

        main.delete_task(task['id'])
        self.assertEqual(main.board()['checklist_items'], [])

    def test_active_timer_prevents_archiving_task_or_project(self):
        project, task = self.create_project_and_task()
        main.start_timer(main.TimerInput(task_id=task['id']))

        self.assert_http_error(409, lambda: main.archive_task(task['id']))
        self.assert_http_error(409, lambda: main.archive_project(project['id']))
        self.assertEqual(main.board()['tasks'][0]['id'], task['id'])

    def test_deleting_task_preserves_entries_and_history(self):
        project, task = self.create_project_and_task()
        main.create_entry(EntryInput(task_id=task['id'], hours=1.5, note='Trabalho feito'))
        with Session(self.engine) as session:
            session.add(History(
                task_title=task['title'],
                old_status='todo',
                new_status='doing',
                created_at=datetime.now(timezone.utc).isoformat(),
            ))
            session.commit()

        main.delete_task(task['id'])
        with Session(self.engine) as session:
            self.assertEqual(session.scalar(select(func.count()).select_from(Entry)), 1)
            self.assertEqual(session.scalar(select(func.count()).select_from(History)), 1)
            self.assertIsNone(session.get(Task, task['id']))

        self.assertEqual(main.delete_project(project['id']), {'ok': True})

    def test_missing_resources_return_not_found(self):
        self.assert_http_error(404, lambda: main.delete_project(999))
        self.assert_http_error(404, lambda: main.delete_task(999))
        self.assert_http_error(404, lambda: main.discard_timer(999))


if __name__ == '__main__':
    unittest.main()
