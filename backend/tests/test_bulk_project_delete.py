import asyncio
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app import main, database as db
from app.models import JiraProjectLink, Project, Task, TrashItem
from app.routers.projects import delete_projects_with_tasks
from app.routers.trash import restore_trash
from app.schemas import ProjectBulkDeleteInput, ProjectInput, TaskInput


class BulkProjectDeleteTest(unittest.TestCase):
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

    def project(self, name, tasks=1):
        row = main.create_project(ProjectInput(name=name))
        made = [main.create_task(TaskInput(title=f'{name} {n}', project_id=row['id'], assignee='Ana')) for n in range(tasks)]
        return row, made

    def count(self, model):
        with Session(self.engine) as s:
            return s.scalar(select(func.count()).select_from(model))

    def test_moves_several_projects_and_their_tasks_to_trash_at_once(self):
        a, _ = self.project('Cliente A', 2)
        b, _ = self.project('Cliente B', 1)
        keep, _ = self.project('Fica', 1)
        with Session(self.engine) as s:
            s.add(JiraProjectLink(site='https://x.atlassian.net', project_key='ION', project_id=a['id'], epic_key='ION-1')); s.commit()
        result = delete_projects_with_tasks(ProjectBulkDeleteInput(ids=[a['id'], b['id'], a['id']]))
        self.assertEqual(result, {'ok': True, 'projects_removed': 2, 'tasks_removed': 3})
        with Session(self.engine) as s:
            self.assertEqual([p.name for p in s.scalars(select(Project))], ['Fica'])
            self.assertEqual(s.scalar(select(func.count()).select_from(Task)), 1)
            self.assertEqual(s.scalar(select(func.count()).select_from(JiraProjectLink)), 0)
            trash = s.scalars(select(TrashItem).where(TrashItem.kind == 'project')).all()
        self.assertEqual(sorted(item.title for item in trash), ['Cliente A', 'Cliente B'])
        restore_trash(next(item.id for item in trash if item.title == 'Cliente B'))
        with Session(self.engine) as s:
            self.assertIn('Cliente B', [p.name for p in s.scalars(select(Project))])

    def test_is_all_or_nothing(self):
        a, _ = self.project('Cliente A')
        b, tasks = self.project('Cliente B')
        main.start_timer(main.TimerInput(task_id=tasks[0]['id']))
        with self.assertRaises(HTTPException) as raised:
            delete_projects_with_tasks(ProjectBulkDeleteInput(ids=[a['id'], b['id']]))
        self.assertEqual(raised.exception.status_code, 409)
        self.assertIn('Cliente B', raised.exception.detail)
        with self.assertRaises(HTTPException) as raised:
            delete_projects_with_tasks(ProjectBulkDeleteInput(ids=[a['id'], 9999]))
        self.assertEqual(raised.exception.status_code, 404)
        self.assertEqual(self.count(Project), 2)
        self.assertEqual(self.count(Task), 2)
        self.assertEqual(self.count(TrashItem), 0)

    def test_requires_at_least_one_project(self):
        with self.assertRaises(ValidationError):
            ProjectBulkDeleteInput(ids=[])


if __name__ == '__main__':
    unittest.main()
