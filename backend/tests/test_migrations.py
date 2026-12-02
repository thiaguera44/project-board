import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import migrations
from app.models import Project, Task, Entry, ChecklistItem


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite:///:memory:')
        migrations.migrate(self.engine)

    def tearDown(self):
        self.engine.dispose()

    def test_versions_are_applied_once(self):
        with self.engine.connect() as connection:
            before = connection.exec_driver_sql('SELECT * FROM schema_migrations').all()
        migrations.migrate(self.engine)
        with self.engine.connect() as connection:
            self.assertEqual(before, connection.exec_driver_sql('SELECT * FROM schema_migrations').all())
        self.assertEqual(len(before), len(migrations.MIGRATIONS))

    def test_app_rename_only_replaces_the_old_default_name(self):
        for old, expected in (('project-board', 'João RunIt'), ('Project Board', 'João RunIt'), ('Meu quadro', 'Meu quadro')):
            with self.engine.begin() as connection:
                connection.exec_driver_sql('DELETE FROM workspace_settings')
                connection.exec_driver_sql("INSERT INTO workspace_settings (id, board_name, theme, appearance, notifications_enabled, wip_limit, timer_reminder_hours) VALUES (1, ?, 'azul', 'light', 1, 0, 3)", (old,))
                migrations.app_rename(connection)
                self.assertEqual(connection.exec_driver_sql('SELECT board_name FROM workspace_settings').scalar(), expected)

    def test_fixed_app_name_replaces_any_custom_board_name(self):
        with self.engine.begin() as connection:
            connection.exec_driver_sql('DELETE FROM workspace_settings')
            connection.exec_driver_sql("INSERT INTO workspace_settings (id, board_name, theme, appearance, notifications_enabled, wip_limit, timer_reminder_hours) VALUES (1, 'Meu quadro', 'azul', 'light', 1, 0, 3)")
            migrations.fixed_app_name(connection)
            self.assertEqual(connection.exec_driver_sql('SELECT board_name FROM workspace_settings').scalar(), 'João RunIt')

    def test_failed_upgrade_rolls_back_schema_and_version(self):
        def fail(connection):
            connection.exec_driver_sql('CREATE TABLE failed_upgrade (id INTEGER)')
            raise RuntimeError('failure')
        with patch.object(migrations, 'MIGRATIONS', migrations.MIGRATIONS + ((11, 'failure', fail),)):
            with self.assertRaises(RuntimeError):
                migrations.migrate(self.engine)
        with self.engine.connect() as connection:
            self.assertIsNone(connection.exec_driver_sql("SELECT name FROM sqlite_master WHERE name='failed_upgrade'").first())
            self.assertEqual(connection.exec_driver_sql('SELECT MAX(version) FROM schema_migrations').scalar(), len(migrations.MIGRATIONS))

    def test_unknown_version_is_rejected(self):
        with self.engine.begin() as connection:
            connection.exec_driver_sql("INSERT INTO schema_migrations VALUES (99, 'future', 'today')")
        with self.assertRaises(RuntimeError):
            migrations.migrate(self.engine)

    def test_invalid_references_are_rejected_and_hours_survive(self):
        with Session(self.engine) as session:
            project = Project(name='Test')
            session.add(project)
            session.flush()
            task = Task(title='Task', project_id=project.id, status='todo', priority='normal', assignee='', due_date='', estimated_hours=0)
            session.add(task)
            session.flush()
            session.add(ChecklistItem(task_id=task.id, title='Item', created_at='today'))
            session.add(Entry(task_id=task.id, task_title=task.title, hours=1, note='', created_at='today'))
            session.commit()
            with self.assertRaises(IntegrityError):
                session.connection().exec_driver_sql('DELETE FROM projects')
            session.rollback()
            with self.assertRaises(IntegrityError):
                session.connection().exec_driver_sql('UPDATE tasks SET project_id=999')
            session.rollback()
            with self.assertRaises(IntegrityError):
                session.connection().exec_driver_sql("INSERT INTO checklist_items (task_id,title,is_done,created_at) VALUES (999,'Invalid',0,'today')")
            session.rollback()
            session.delete(task)
            session.commit()
            self.assertEqual(session.query(ChecklistItem).count(), 0)
            self.assertEqual(session.query(Entry).count(), 1)

    def test_existing_orphans_are_preserved(self):
        engine = create_engine('sqlite:///:memory:')
        try:
            with engine.begin() as connection:
                connection.exec_driver_sql('CREATE TABLE checklist_items (id INTEGER PRIMARY KEY, task_id INTEGER, title TEXT, is_done BOOLEAN, created_at TEXT)')
                connection.exec_driver_sql("INSERT INTO checklist_items VALUES (1,999,'Keep',0,'today')")
            migrations.migrate(engine)
            with engine.connect() as connection:
                self.assertEqual(connection.exec_driver_sql('SELECT title FROM checklist_items').scalar(), 'Keep')
        finally:
            engine.dispose()

    def test_existing_jira_link_is_preserved_by_refinement(self):
        engine=create_engine('sqlite:///:memory:')
        try:
            with engine.begin() as connection:
                connection.exec_driver_sql('CREATE TABLE jira_links (task_id INTEGER PRIMARY KEY,site VARCHAR NOT NULL,issue_key VARCHAR NOT NULL,summary VARCHAR NOT NULL)')
                connection.exec_driver_sql("INSERT INTO jira_links VALUES (17,'https://ionsistemas.atlassian.net','ION-123','Preservada')")
            migrations.migrate(engine)
            with engine.connect() as connection:
                self.assertEqual(connection.exec_driver_sql('SELECT issue_key,origin,project_key,snapshot FROM jira_links').first(),('ION-123','linked','ION','{}'))
        finally:engine.dispose()
