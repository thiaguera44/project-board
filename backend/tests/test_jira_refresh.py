"""Automatic refresh of imported Jira tasks: updates, conflicts and epic status."""
import unittest
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import database as db
from app.models import JiraLink, JiraProjectLink, Project, Task
from app.routers import jira_management as management
from app.jira_refresh import refresh_linked, keep_local
import test_jira_management as tjm


def base():
    return tjm.JiraManagementTests


class JiraRefreshTests(unittest.TestCase):
    def setUp(self): base().setUp(self)
    def tearDown(self): base().tearDown(self)
    def issue(self, *args, **kwargs): return base().issue(self, *args, **kwargs)
    def prepare(self): return base().prepare(self)
    def import_one(self): return base().import_one(self)
    def load(self, task_id):
        with Session(db.engine) as s: return s.get(Task, task_id)

    def test_brings_remote_changes_without_creating_tasks(self):
        task_id = self.import_one()
        self.remote.issue.return_value = self.issue(title='Novo título no Jira')
        with Session(db.engine) as s: before = len(list(s.scalars(select(Task))))
        result = refresh_linked()
        self.assertEqual((result['checked'], result['updated'], result['conflicts']), (1, 1, []))
        self.assertEqual(self.load(task_id).title, 'Novo título no Jira')
        with Session(db.engine) as s: self.assertEqual(len(list(s.scalars(select(Task)))), before)

    def test_keeps_local_edit_when_jira_did_not_change(self):
        task_id = self.import_one()
        with Session(db.engine) as s: s.get(Task, task_id).title = 'Título local'; s.commit()
        self.assertEqual(refresh_linked()['conflicts'], [])
        self.assertEqual(self.load(task_id).title, 'Título local')

    def test_conflict_is_reported_then_resolved_either_way(self):
        task_id = self.import_one()
        with Session(db.engine) as s: s.get(Task, task_id).title = 'Título local'; s.commit()
        self.remote.issue.return_value = self.issue(title='Título remoto')
        conflicts = refresh_linked()['conflicts']
        self.assertEqual([(c['field'], c['local'], c['remote']) for c in conflicts], [('title', 'Título local', 'Título remoto')])
        self.assertEqual(self.load(task_id).title, 'Título local')
        # Keep local: the conflict stops being offered while Jira does not change again.
        keep_local('ION-200', ['title'])
        self.assertEqual(refresh_linked()['conflicts'], [])
        self.assertEqual(self.load(task_id).title, 'Título local')
        # Jira changes again: both sides differ from the reference, so it is a conflict again.
        self.remote.issue.return_value = self.issue(title='Outro título remoto')
        self.assertEqual(len(refresh_linked()['conflicts']), 1)
        # Use Jira: the chosen field is taken with overwrite.
        refresh_linked(['ION-200'], ['title'], True)
        self.assertEqual(self.load(task_id).title, 'Outro título remoto')
        self.assertEqual(refresh_linked()['conflicts'], [])

    def test_manual_links_are_not_overwritten(self):
        self.remote.issue.return_value = self.issue('ION-123', 'Título do Jira')
        refresh_linked()
        self.assertEqual(self.load(self.task['id']).title, 'Tarefa')

    def test_epic_project_follows_epic_status_changes(self):
        with Session(db.engine) as s:
            project = Project(name='Épico'); s.add(project); s.flush()
            s.add(JiraProjectLink(site=self.remote.site, project_key='ION', project_id=project.id, epic_key='ION-1')); s.commit(); project_id = project.id
        self.remote.issue.return_value = self.issue('ION-1', 'Épico', '3', 'done')
        self.assertEqual(refresh_linked()['projects_updated'], 1)
        with Session(db.engine) as s: self.assertEqual(s.get(Project, project_id).status, 'done')
        # A local choice stays until the epic moves again in Jira.
        with Session(db.engine) as s: s.get(Project, project_id).status = 'waiting'; s.commit()
        refresh_linked()
        with Session(db.engine) as s: self.assertEqual(s.get(Project, project_id).status, 'waiting')
        # The epic moves in Jira while the project was changed here: both changed, so it is a conflict to decide.
        self.remote.issue.return_value = self.issue('ION-1', 'Épico', '2', 'indeterminate')
        conflicts = refresh_linked()['conflicts']
        self.assertEqual([(c['field'], c['project_id'], c['local'], c['remote']) for c in conflicts], [('project_status', project_id, 'waiting', 'active')])
        with Session(db.engine) as s: self.assertEqual(s.get(Project, project_id).status, 'waiting')
        from app.jira_refresh import resolve_project
        resolve_project(project_id, 'jira')
        with Session(db.engine) as s: self.assertEqual(s.get(Project, project_id).status, 'active')
        self.assertEqual(refresh_linked()['conflicts'], [])

    def test_refresh_runs_in_the_queue(self):
        self.import_one()
        from app import sync_jobs
        job = sync_jobs.start('jira', 'refresh', {})
        self.assertIn(sync_jobs.get(job['id'])['state'], ('success', 'partial'))


if __name__ == '__main__':
    unittest.main()
