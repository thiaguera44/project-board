"""Regression tests for the December 2026 reliability and performance review."""
import asyncio
import json
import unittest
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

from sqlalchemy import create_engine, select
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import Session

from app import main, migrations, database as db
from app.models import ActiveTimer, Attachment, Entry, History, Task
from app.schemas import BackupPayload, EntryInput, ProjectInput, TaskInput, TaskOrderInput, TimerInput
from app.time_utils import local_date


def local_night(day: str, hour=23, minute=30) -> str:
    """UTC ISO timestamp for a late local hour (it is already the next day in UTC for UTC-3)."""
    moment = datetime.fromisoformat(f'{day}T{hour:02d}:{minute:02d}:00').astimezone()
    return moment.astimezone(timezone.utc).isoformat()


class AppTestCase(unittest.TestCase):
    def setUp(self):
        # StaticPool: one shared in-memory database, also for the upload worker thread.
        self.engine = create_engine('sqlite:///:memory:', connect_args={'check_same_thread': False}, poolclass=StaticPool)
        self.engine_patch = patch.object(db, 'engine', self.engine); self.engine_patch.start()
        self.queue_patch = patch('app.sync_jobs.pool.submit', side_effect=lambda function, *args: function(*args)); self.queue_patch.start()
        self.lifespan = main.lifespan(main.app)
        asyncio.run(self.lifespan.__aenter__())
        self.project = main.create_project(ProjectInput(name='Projeto'))

    def tearDown(self):
        asyncio.run(self.lifespan.__aexit__(None, None, None))
        self.queue_patch.stop(); self.engine_patch.stop()

    def task(self, title='Tarefa', status='todo'):
        return main.create_task(TaskInput(title=title, project_id=self.project['id'], assignee='Ana', status=status))

    def task_input(self, task, **changes):
        values = {key: task[key] for key in ('title', 'project_id', 'status', 'priority', 'assignee', 'estimated_hours', 'recurrence')}
        values.update(due_date=task['due_date'] or None, recurrence_end=task['recurrence_end'] or None)
        values.update(changes)
        return TaskInput(**values)


class TimeTrackingTests(AppTestCase):
    def test_timer_entry_keeps_session_bounds_and_local_day(self):
        task = self.task()
        main.start_timer(TimerInput(task_id=task['id']))
        started = local_night('2026-11-30')
        with Session(self.engine) as s:
            timer = s.scalar(select(ActiveTimer))
            timer.started_at = started; timer.session_started_at = started; s.commit()
        entry = main.stop_timer(task['id'])
        self.assertEqual(entry['started_at'], started)
        self.assertTrue(entry['finished_at'])
        self.assertEqual(entry['work_date'], '2026-11-30')  # the local day, not the UTC one

    def test_resume_keeps_original_session_start(self):
        task = self.task()
        first = main.start_timer(TimerInput(task_id=task['id']))
        main.pause_timer(task['id']); main.resume_timer(task['id'])
        entry = main.stop_timer(task['id'])
        self.assertEqual(entry['started_at'], first['session_started_at'])

    def test_manual_entry_uses_informed_day(self):
        task = self.task()
        entry = main.create_entry(EntryInput(task_id=task['id'], hours=1, note='', work_date=date(2026, 9, 30)))
        self.assertEqual(entry['work_date'], '2026-09-30')
        today = main.create_entry(EntryInput(task_id=task['id'], hours=1, note=''))
        self.assertEqual(today['work_date'], date.today().isoformat())

    def test_daily_review_groups_by_local_day(self):
        from app.routers.time_review import review
        task = self.task()
        with Session(self.engine) as s:
            s.add(Entry(task_id=task['id'], task_title='Tarefa', hours=1, note='', created_at=local_night('2026-11-30', 22, 0), work_date='2026-11-30')); s.commit()
        self.assertEqual(review(date(2026, 11, 30))['hours'], 1)
        self.assertEqual(review(date(2026, 12, 1))['hours'], 0)


class CompletionTests(AppTestCase):
    def test_completing_task_stops_running_timer(self):
        task = self.task()
        main.start_timer(TimerInput(task_id=task['id']))
        saved = main.update_task(task['id'], self.task_input(task, status='done'))
        self.assertTrue(saved['completed_at'])
        with Session(self.engine) as s:
            self.assertIsNone(s.scalar(select(ActiveTimer)))
            entries = list(s.scalars(select(Entry)))
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].note, 'Cronômetro')

    def test_reopening_clears_completion_date(self):
        task = self.task(status='done')
        self.assertTrue(task['completed_at'])
        reopened = main.update_task(task['id'], self.task_input(task, status='doing'))
        self.assertEqual(reopened['completed_at'], '')

    def test_history_lists_each_move_once(self):
        task = self.task()
        main.update_task(task['id'], self.task_input(task, status='doing'))
        with Session(self.engine) as s:  # legacy row written by older versions next to the audit
            s.add(History(task_title='Tarefa', old_status='todo', new_status='doing', created_at=datetime.now(timezone.utc).isoformat()))
            s.add(History(task_title='Antiga', old_status='doing', new_status='done', created_at='2025-01-01T10:00:00+00:00'))
            s.commit()
        moves = main.board()['history']
        self.assertEqual([(m['task_title'], m['new_status']) for m in moves], [('Antiga', 'done'), ('Tarefa', 'doing')])


class OrderTests(AppTestCase):
    def test_manual_order_is_persisted_and_new_cards_go_last(self):
        first, second, third = self.task('A'), self.task('B'), self.task('C')
        main.reorder_tasks(TaskOrderInput(task_ids=[third['id'], first['id'], second['id']]))
        self.assertEqual([t['title'] for t in main.board()['tasks']], ['C', 'A', 'B'])
        self.task('D')
        self.assertEqual([t['title'] for t in main.board()['tasks']][-1], 'D')

    def test_order_does_not_pollute_task_history(self):
        from app.routers.task_details import task_history
        first, second = self.task('A'), self.task('B')
        before = len(task_history(first['id']))
        main.reorder_tasks(TaskOrderInput(task_ids=[second['id'], first['id']]))
        self.assertEqual(len(task_history(first['id'])), before)


class UploadTests(AppTestCase):
    def setUp(self):
        super().setUp()
        import tempfile
        from pathlib import Path
        self.folder = tempfile.TemporaryDirectory()
        root = Path(self.folder.name)
        (root / 'attachments').mkdir()
        self.paths = [patch.object(db, 'attachments_dir', root / 'attachments'), patch.object(db, 'database_path', root / 'board.db')]
        for item in self.paths: item.start()

    def tearDown(self):
        for item in self.paths: item.stop()
        self.folder.cleanup()
        super().tearDown()

    def upload(self, task_id, content: bytes, name='nota.txt'):
        from starlette.requests import Request
        from app.routers.task_details import upload_attachment
        chunks = [content[i:i + 4096] for i in range(0, len(content), 4096)] or [b'']
        async def receive():
            body = chunks.pop(0) if chunks else b''
            return {'type': 'http.request', 'body': body, 'more_body': bool(chunks)}
        scope = {'type': 'http', 'method': 'POST', 'path': '/', 'headers': [(b'content-length', str(len(content)).encode())], 'query_string': b''}
        return asyncio.run(upload_attachment(task_id, Request(scope, receive), name))

    def test_binary_upload_is_stored(self):
        task = self.task()
        row = self.upload(task['id'], b'x' * 10000)
        self.assertEqual(row['size'], 10000)
        self.assertEqual((db.attachments_dir / row['stored_name']).read_bytes(), b'x' * 10000)
        self.assertEqual(list((db.database_path.parent / '.uploads').iterdir()), [])  # no temporary leftovers

    def test_empty_upload_is_rejected(self):
        from fastapi import HTTPException
        task = self.task()
        with self.assertRaises(HTTPException):
            self.upload(task['id'], b'')
        with Session(self.engine) as s:
            self.assertIsNone(s.scalar(select(Attachment)))


class BackupCompatibilityTests(AppTestCase):
    def test_round_trip_keeps_new_fields_and_old_backups_get_local_day(self):
        task = self.task(status='done')
        main.create_entry(EntryInput(task_id=task['id'], hours=1, note='', work_date=date(2026, 9, 30)))
        backup = main.export_backup()
        main.restore_backup(BackupPayload.model_validate(backup))
        board = main.board()
        self.assertEqual(board['tasks'][0]['completed_at'], task['completed_at'])
        self.assertEqual(board['entries'][0]['work_date'], '2026-09-30')
        old = json.loads(json.dumps(backup))
        for entry in old['entries']:
            entry.pop('work_date'); entry['created_at'] = local_night('2026-11-30'); entry['runrunit_sync_error'] = ''
        old['tasks'][0]['runrunit_snapshot'] = 'antigo'  # retired fields are ignored
        main.restore_backup(BackupPayload.model_validate(old))
        self.assertEqual(main.board()['entries'][0]['work_date'], '2026-11-30')


LEGACY_TABLES = (
    'CREATE TABLE projects (id INTEGER NOT NULL, name VARCHAR NOT NULL, description VARCHAR NOT NULL, is_archived BOOLEAN NOT NULL, runrunit_id INTEGER, PRIMARY KEY (id))',
    'CREATE TABLE tasks (id INTEGER NOT NULL, title VARCHAR NOT NULL, project_id INTEGER NOT NULL, status VARCHAR NOT NULL, priority VARCHAR NOT NULL, assignee VARCHAR NOT NULL, due_date VARCHAR NOT NULL, estimated_hours FLOAT NOT NULL, is_archived BOOLEAN NOT NULL, recurrence VARCHAR NOT NULL, recurrence_end VARCHAR NOT NULL, runrunit_id INTEGER, runrunit_board_id INTEGER, runrunit_task_title VARCHAR NOT NULL, runrunit_board_name VARCHAR NOT NULL, runrunit_origin VARCHAR NOT NULL, runrunit_last_synced_status VARCHAR NOT NULL, runrunit_status_error VARCHAR NOT NULL, runrunit_snapshot VARCHAR NOT NULL, PRIMARY KEY (id))',
    'CREATE TABLE entries (id INTEGER NOT NULL, task_id INTEGER NOT NULL, task_title VARCHAR NOT NULL, hours FLOAT NOT NULL, note VARCHAR NOT NULL, created_at VARCHAR NOT NULL, runrunit_synced_at VARCHAR, runrunit_work_period_id INTEGER, runrunit_sync_attempted_at VARCHAR, runrunit_sync_error VARCHAR NOT NULL, PRIMARY KEY (id))',
    'CREATE TABLE active_timer (id INTEGER NOT NULL, task_id INTEGER NOT NULL, started_at VARCHAR NOT NULL, elapsed_seconds FLOAT NOT NULL DEFAULT 0, paused_at VARCHAR, PRIMARY KEY (id))',
    'CREATE TABLE runrunit_settings (id INTEGER NOT NULL, board_id INTEGER, board_name VARCHAR NOT NULL, last_sync_at VARCHAR, mapped_user_id VARCHAR NOT NULL, mapped_user_name VARCHAR NOT NULL, auto_sync_hours BOOLEAN NOT NULL, PRIMARY KEY (id))',
)


class UpgradeTests(unittest.TestCase):
    """A database created by version 1.2 (Runrun.it columns NOT NULL without default)."""

    def setUp(self):
        self.engine = create_engine('sqlite:///:memory:')
        with self.engine.begin() as c:
            for ddl in LEGACY_TABLES: c.exec_driver_sql(ddl)
        with patch.object(migrations, 'MIGRATIONS', migrations.MIGRATIONS[:11]):
            migrations.migrate(self.engine)
        late = local_night('2026-11-30')
        with self.engine.begin() as c:
            c.exec_driver_sql("INSERT INTO projects VALUES (1, 'P', '', 0, 77)")
            c.exec_driver_sql("INSERT INTO tasks VALUES (1, 'Feita', 1, 'done', 'medium', 'Ana', '', 0, 0, 'none', '', 501, NULL, 'No Runrun', '', '', '', '', '')")
            c.exec_driver_sql("INSERT INTO tasks VALUES (2, 'Aberta', 1, 'todo', 'medium', 'Ana', '', 0, 0, 'none', '', NULL, NULL, '', '', '', '', '', '')")
            c.exec_driver_sql("INSERT INTO entries VALUES (1, 1, 'Feita', 1.5, '', ?, NULL, NULL, NULL, '')", (late,))
            c.exec_driver_sql("INSERT INTO task_activity (task_id, task_title, actor, action, changes, created_at) VALUES (1, 'Feita', 'Ana', 'updated', ?, '2026-11-29T15:00:00+00:00')",
                              (json.dumps([{'field': 'status', 'old': 'doing', 'new': 'done'}]),))

    def tearDown(self):
        self.engine.dispose()

    def test_upgrade_backfills_and_retires_runrun_columns(self):
        migrations.migrate(self.engine)
        with self.engine.connect() as c:
            self.assertEqual(c.exec_driver_sql('SELECT work_date FROM entries').scalar(), '2026-11-30')
            self.assertEqual(c.exec_driver_sql('SELECT completed_at FROM tasks WHERE id=1').scalar(), '2026-11-29T15:00:00+00:00')
            self.assertEqual(c.exec_driver_sql('SELECT completed_at FROM tasks WHERE id=2').scalar(), '')
            self.assertEqual([r[0] for r in c.exec_driver_sql('SELECT position FROM tasks ORDER BY id')], [1, 2])
            for table in ('tasks', 'entries', 'projects'):
                names = {row[1] for row in c.exec_driver_sql(f'PRAGMA table_info({table})')}
                self.assertFalse(any(name.startswith('runrunit') for name in names), table)
            archive = {(r[0], r[1]): json.loads(r[2]) for r in c.exec_driver_sql('SELECT source, record_id, content FROM legacy_runrun_archive')}
        self.assertEqual(archive[('tasks', 1)], {'runrunit_id': 501, 'runrunit_task_title': 'No Runrun'})
        self.assertEqual(archive[('projects', 1)], {'runrunit_id': 77})
        self.assertNotIn(('tasks', 2), archive)
        with Session(self.engine) as s:  # inserts work again without the retired columns
            s.add(Task(title='Nova', project_id=1, status='todo', priority='low', assignee='Ana', due_date='', estimated_hours=0)); s.commit()

    def test_fresh_database_has_no_runrun_columns(self):
        engine = create_engine('sqlite:///:memory:')
        migrations.migrate(engine)
        with engine.connect() as c:
            names = {row[1] for row in c.exec_driver_sql('PRAGMA table_info(tasks)')}
        self.assertIn('completed_at', names)
        self.assertFalse(any(name.startswith('runrunit') for name in names))


class HelperTests(unittest.TestCase):
    def test_local_date(self):
        moment = datetime(2026, 12, 1, 23, 30).astimezone()
        self.assertEqual(local_date(moment.astimezone(timezone.utc).isoformat()), '2026-12-01')
        self.assertEqual(local_date((moment + timedelta(hours=2)).astimezone(timezone.utc).isoformat()), '2026-12-02')


if __name__ == '__main__':
    unittest.main()


class ProjectAndWorkflowTests(AppTestCase):
    def test_project_status_priority_and_dates(self):
        from app.schemas import ProjectInput
        saved = main.update_project(self.project['id'], ProjectInput(name='Projeto', status='waiting', priority='high', start_date=date(2026, 12, 1), due_date=date(2026, 12, 20)))
        self.assertEqual((saved['status'], saved['priority'], saved['start_date'], saved['due_date']), ('waiting', 'high', '2026-12-01', '2026-12-20'))
        from pydantic import ValidationError
        with self.assertRaises(ValidationError):
            ProjectInput(name='X', start_date=date(2026, 12, 2), due_date=date(2026, 12, 1))
        backup = main.export_backup(); main.restore_backup(BackupPayload.model_validate(backup))
        self.assertEqual(main.board()['projects'][0]['status'], 'waiting')

    def test_workflow_settings(self):
        from app.schemas import SettingsInput
        main.update_settings(SettingsInput(board_name='Quadro', wip_limit=3, timer_reminder_hours=2))
        settings = main.get_settings()
        self.assertEqual((settings['wip_limit'], settings['timer_reminder_hours']), (3, 2))
        self.assertEqual(SettingsInput(board_name='Antigo').timer_reminder_hours, 3)


class ForgottenTimerTests(unittest.TestCase):
    def board(self, **timer):
        return {'tasks': [{'id': 1, 'title': 'Relatório', 'status': 'doing', 'is_archived': False, 'dependency_ids': []}],
                'active_timers': [{'task_id': 1, 'started_at': '2026-12-01T10:00:00+00:00', 'session_started_at': '2026-12-01T10:00:00+00:00', 'elapsed_seconds': 0, 'paused_at': None, **timer}]}

    def test_warns_once_after_configured_hours(self):
        from app.notifications import notification_events, mark_notified
        now = datetime(2026, 12, 1, 13, 1, tzinfo=timezone.utc)
        events, state = notification_events(self.board(), {}, date(2026, 12, 1), now=now, reminder_hours=3)
        self.assertEqual([e['title'] for e in events], ['Cronômetro ligado há muito tempo'])
        mark_notified(state, events[0]['key'])
        self.assertEqual(notification_events(self.board(), state, date(2026, 12, 1), now=now, reminder_hours=3)[0], [])

    def test_paused_short_or_disabled_do_not_warn(self):
        from app.notifications import notification_events
        now = datetime(2026, 12, 1, 13, 1, tzinfo=timezone.utc)
        self.assertEqual(notification_events(self.board(), {}, date(2026, 12, 1), now=now, reminder_hours=4)[0], [])
        self.assertEqual(notification_events(self.board(paused_at='2026-12-01T11:00:00+00:00', elapsed_seconds=3600), {}, date(2026, 12, 1), now=now)[0], [])
        self.assertEqual(notification_events(self.board(), {}, date(2026, 12, 1), now=now, reminder_hours=0)[0], [])


class ProjectStatusMigrationTests(unittest.TestCase):
    def test_finished_projects_start_as_done(self):
        engine = create_engine('sqlite:///:memory:')
        with patch.object(migrations, 'MIGRATIONS', migrations.MIGRATIONS[:12]):
            migrations.migrate(engine)
        with engine.begin() as c:
            c.exec_driver_sql("INSERT INTO projects (id, name, description, is_archived) VALUES (1,'Feito','',0),(2,'Aberto','',0),(3,'Vazio','',0)")
            c.exec_driver_sql("INSERT INTO tasks (id,title,project_id,status,priority,assignee,due_date,estimated_hours,is_archived,recurrence,recurrence_end,completed_at,position) VALUES (1,'a',1,'done','low','A','',0,0,'none','','',1),(2,'b',2,'done','low','A','',0,0,'none','','',2),(3,'c',2,'todo','low','A','',0,0,'none','','',3)")
        migrations.migrate(engine)
        with engine.connect() as c:
            self.assertEqual(dict(c.exec_driver_sql('SELECT name, status FROM projects').all()), {'Feito': 'done', 'Aberto': 'active', 'Vazio': 'active'})
