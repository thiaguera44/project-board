"""Ordered, transactional SQLite schema upgrades."""
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from app import database as db
from app.models import Base, task_label_index, task_dependency_index, timer_task_index


def legacy_columns(connection):
    columns = {row[1] for row in connection.exec_driver_sql('PRAGMA table_info(active_timer)')}
    if 'elapsed_seconds' not in columns:
        connection.exec_driver_sql('ALTER TABLE active_timer ADD COLUMN elapsed_seconds FLOAT NOT NULL DEFAULT 0')
    if 'paused_at' not in columns:
        connection.exec_driver_sql('ALTER TABLE active_timer ADD COLUMN paused_at VARCHAR')
    settings_columns = {row[1] for row in connection.exec_driver_sql('PRAGMA table_info(workspace_settings)')}
    if 'appearance' not in settings_columns:
        connection.exec_driver_sql("ALTER TABLE workspace_settings ADD COLUMN appearance VARCHAR NOT NULL DEFAULT 'light'")
    if 'notifications_enabled' not in settings_columns:
        connection.exec_driver_sql('ALTER TABLE workspace_settings ADD COLUMN notifications_enabled BOOLEAN NOT NULL DEFAULT 1')
    project_columns = {row[1] for row in connection.exec_driver_sql('PRAGMA table_info(projects)')}
    if 'is_archived' not in project_columns:
        connection.exec_driver_sql('ALTER TABLE projects ADD COLUMN is_archived BOOLEAN NOT NULL DEFAULT 0')
    task_columns = {row[1] for row in connection.exec_driver_sql('PRAGMA table_info(tasks)')}
    if 'is_archived' not in task_columns:
        connection.exec_driver_sql('ALTER TABLE tasks ADD COLUMN is_archived BOOLEAN NOT NULL DEFAULT 0')
    if 'recurrence' not in task_columns:
        connection.exec_driver_sql("ALTER TABLE tasks ADD COLUMN recurrence VARCHAR NOT NULL DEFAULT 'none'")
    if 'recurrence_end' not in task_columns:
        connection.exec_driver_sql("ALTER TABLE tasks ADD COLUMN recurrence_end VARCHAR NOT NULL DEFAULT ''")
    if 'runrunit_id' not in project_columns:
        connection.exec_driver_sql('ALTER TABLE projects ADD COLUMN runrunit_id INTEGER')
    if 'runrunit_id' not in task_columns:
        connection.exec_driver_sql('ALTER TABLE tasks ADD COLUMN runrunit_id INTEGER')
    if 'runrunit_board_id' not in task_columns:
        connection.exec_driver_sql('ALTER TABLE tasks ADD COLUMN runrunit_board_id INTEGER')
    if 'runrunit_task_title' not in task_columns:
        connection.exec_driver_sql("ALTER TABLE tasks ADD COLUMN runrunit_task_title VARCHAR NOT NULL DEFAULT ''")
    if 'runrunit_board_name' not in task_columns:
        connection.exec_driver_sql("ALTER TABLE tasks ADD COLUMN runrunit_board_name VARCHAR NOT NULL DEFAULT ''")
    if 'runrunit_origin' not in task_columns:
        connection.exec_driver_sql("ALTER TABLE tasks ADD COLUMN runrunit_origin VARCHAR NOT NULL DEFAULT ''")
    if 'runrunit_last_synced_status' not in task_columns:
        connection.exec_driver_sql("ALTER TABLE tasks ADD COLUMN runrunit_last_synced_status VARCHAR NOT NULL DEFAULT ''")
    if 'runrunit_status_error' not in task_columns:
        connection.exec_driver_sql("ALTER TABLE tasks ADD COLUMN runrunit_status_error VARCHAR NOT NULL DEFAULT ''")
    if 'runrunit_snapshot' not in task_columns:
        connection.exec_driver_sql("ALTER TABLE tasks ADD COLUMN runrunit_snapshot VARCHAR NOT NULL DEFAULT ''")
    entry_columns = {row[1] for row in connection.exec_driver_sql('PRAGMA table_info(entries)')}
    if 'runrunit_synced_at' not in entry_columns:
        connection.exec_driver_sql('ALTER TABLE entries ADD COLUMN runrunit_synced_at VARCHAR')
    if 'runrunit_work_period_id' not in entry_columns:
        connection.exec_driver_sql('ALTER TABLE entries ADD COLUMN runrunit_work_period_id INTEGER')
    if 'runrunit_sync_attempted_at' not in entry_columns:
        connection.exec_driver_sql('ALTER TABLE entries ADD COLUMN runrunit_sync_attempted_at VARCHAR')
    if 'runrunit_sync_error' not in entry_columns:
        connection.exec_driver_sql("ALTER TABLE entries ADD COLUMN runrunit_sync_error VARCHAR NOT NULL DEFAULT ''")
    runrun_settings_columns = {row[1] for row in connection.exec_driver_sql('PRAGMA table_info(runrunit_settings)')}
    # The Runrun.it tables only exist in databases created by older versions.
    if runrun_settings_columns and 'last_sync_at' not in runrun_settings_columns:
        connection.exec_driver_sql('ALTER TABLE runrunit_settings ADD COLUMN last_sync_at VARCHAR')
    if runrun_settings_columns and 'mapped_user_id' not in runrun_settings_columns:
        connection.exec_driver_sql("ALTER TABLE runrunit_settings ADD COLUMN mapped_user_id VARCHAR NOT NULL DEFAULT ''")
    if runrun_settings_columns and 'mapped_user_name' not in runrun_settings_columns:
        connection.exec_driver_sql("ALTER TABLE runrunit_settings ADD COLUMN mapped_user_name VARCHAR NOT NULL DEFAULT ''")
    if runrun_settings_columns and 'auto_sync_hours' not in runrun_settings_columns:
        connection.exec_driver_sql('ALTER TABLE runrunit_settings ADD COLUMN auto_sync_hours BOOLEAN NOT NULL DEFAULT 0')
    for index in (timer_task_index, task_label_index, task_dependency_index):
        index.create(connection, checkfirst=True)


REFERENCES = (
    ('tasks', 'project_id', 'projects'),
    ('checklist_items', 'task_id', 'tasks'),
    ('task_comments', 'task_id', 'tasks'),
    ('attachments', 'task_id', 'tasks'),
    ('task_labels', 'task_id', 'tasks'),
    ('task_labels', 'label_id', 'labels'),
    ('task_dependencies', 'task_id', 'tasks'),
    ('task_dependencies', 'depends_on_id', 'tasks'),
    ('active_timer', 'task_id', 'tasks'),
)


def reference_integrity(connection):
    # Existing orphan rows are preserved. New invalid links are rejected.
    # Hours/history intentionally survive deletion and are not included here.
    for table, column, parent in REFERENCES:
        name = f'{table}_{column}'
        connection.exec_driver_sql(f'CREATE INDEX IF NOT EXISTS ix_{name} ON {table} ({column})')
        for action, suffix in (('INSERT', 'insert'), (f'UPDATE OF {column}', 'update')):
            connection.exec_driver_sql(f"""CREATE TRIGGER IF NOT EXISTS ref_{name}_{suffix}
                BEFORE {action} ON {table}
                WHEN NOT EXISTS (SELECT 1 FROM {parent} WHERE id = NEW.{column})
                BEGIN SELECT RAISE(ABORT, 'Invalid reference: {name}'); END""")
        if parent == 'projects':
            connection.exec_driver_sql("""CREATE TRIGGER IF NOT EXISTS ref_projects_delete
                BEFORE DELETE ON projects WHEN EXISTS (SELECT 1 FROM tasks WHERE project_id = OLD.id)
                BEGIN SELECT RAISE(ABORT, 'Project still has tasks'); END""")
        else:
            connection.exec_driver_sql(f"""CREATE TRIGGER IF NOT EXISTS ref_{name}_delete
                AFTER DELETE ON {parent}
                BEGIN DELETE FROM {table} WHERE {column} = OLD.id; END""")
        connection.exec_driver_sql(f"""CREATE TRIGGER IF NOT EXISTS ref_{name}_parent_update
            BEFORE UPDATE OF id ON {parent}
            WHEN NEW.id != OLD.id AND EXISTS (SELECT 1 FROM {table} WHERE {column} = OLD.id)
            BEGIN SELECT RAISE(ABORT, 'Referenced identifier cannot change'); END""")
    for action, suffix in (('INSERT', 'insert'), ('UPDATE OF task_id, depends_on_id', 'update')):
        connection.exec_driver_sql(f"""CREATE TRIGGER IF NOT EXISTS dependency_self_{suffix}
            BEFORE {action} ON task_dependencies WHEN NEW.task_id = NEW.depends_on_id
            BEGIN SELECT RAISE(ABORT, 'Task cannot depend on itself'); END""")


def interface_preferences(connection):
    from app.models import InterfacePreferences
    InterfacePreferences.__table__.create(connection, checkfirst=True)


def trash_items(connection):
    from app.models import TrashItem
    TrashItem.__table__.create(connection, checkfirst=True)


def automatic_backup_settings(connection):
    from app.models import AutomaticBackupSettings
    AutomaticBackupSettings.__table__.create(connection, checkfirst=True)


def task_activity(connection):
    from app.models import TaskActivity
    TaskActivity.__table__.create(connection, checkfirst=True)


def jira_tables(connection):
    from app.models import JiraLink,JiraWorklog
    JiraLink.__table__.create(connection,checkfirst=True)
    JiraWorklog.__table__.create(connection,checkfirst=True)


def jira_refinements(connection):
    columns={row[1] for row in connection.exec_driver_sql('PRAGMA table_info(jira_links)')}
    for name,default in [('origin','linked'),('project_key',''),('snapshot','{}'),('last_status',''),('status_error','')]:
        if name not in columns:connection.exec_driver_sql(f"ALTER TABLE jira_links ADD COLUMN {name} VARCHAR NOT NULL DEFAULT '{default}'")
    connection.exec_driver_sql("UPDATE jira_links SET project_key=substr(issue_key,1,instr(issue_key,'-')-1) WHERE project_key=''")
    from app.models import JiraProjectLink,JiraPreferences,JiraLog
    for model in (JiraProjectLink,JiraPreferences,JiraLog):model.__table__.create(connection,checkfirst=True)

def jira_reconciliation(connection):
    columns={row[1] for row in connection.exec_driver_sql('PRAGMA table_info(jira_worklogs)')}
    for name,kind,default in [('reference','VARCHAR',"''"),('requested_seconds','INTEGER','0'),('requested_started','VARCHAR',"''"),('note_hash','VARCHAR',"''"),('checked_at','VARCHAR',"''")]:
        if name not in columns:connection.exec_driver_sql(f'ALTER TABLE jira_worklogs ADD COLUMN {name} {kind} NOT NULL DEFAULT {default}')

def background_jobs(connection):
    from app.models import SyncJob
    SyncJob.__table__.create(connection,checkfirst=True)

def jira_epic_projects(connection):
    columns={row[1] for row in connection.exec_driver_sql('PRAGMA table_info(jira_project_links)')}
    if 'epic_key' not in columns:
        connection.exec_driver_sql("ALTER TABLE jira_project_links ADD COLUMN epic_key VARCHAR NOT NULL DEFAULT ''")

def columns(connection, table):
    return {row[1] for row in connection.exec_driver_sql(f'PRAGMA table_info({table})')}


RUNRUN_COLUMNS = {
    'projects': ('runrunit_id',),
    'tasks': ('runrunit_id', 'runrunit_board_id', 'runrunit_task_title', 'runrunit_board_name',
              'runrunit_origin', 'runrunit_last_synced_status', 'runrunit_status_error', 'runrunit_snapshot'),
    'entries': ('runrunit_synced_at', 'runrunit_work_period_id', 'runrunit_sync_attempted_at', 'runrunit_sync_error'),
}


def time_tracking_and_cleanup(connection):
    """Local work dates, session bounds, completion dates, card order and Runrun.it cleanup."""
    import json
    from app.time_utils import local_date
    add = {
        'entries': (('work_date', "VARCHAR NOT NULL DEFAULT ''"), ('started_at', 'VARCHAR'), ('finished_at', 'VARCHAR')),
        'tasks': (('completed_at', "VARCHAR NOT NULL DEFAULT ''"), ('position', 'INTEGER')),
        'active_timer': (('session_started_at', "VARCHAR NOT NULL DEFAULT ''"),),
    }
    for table, definitions in add.items():
        existing = columns(connection, table)
        for name, kind in definitions:
            if name not in existing:
                connection.exec_driver_sql(f'ALTER TABLE {table} ADD COLUMN {name} {kind}')

    # Hours were grouped by the UTC day; store the real local day once.
    for entry_id, created_at in connection.exec_driver_sql("SELECT id, created_at FROM entries WHERE work_date = ''").all():
        try: day = local_date(created_at)
        except ValueError: day = str(created_at)[:10]
        connection.exec_driver_sql('UPDATE entries SET work_date = ? WHERE id = ?', (day, entry_id))
    connection.exec_driver_sql("UPDATE active_timer SET session_started_at = started_at WHERE session_started_at = ''")
    # Keep the current order of the cards (creation order) as the starting point.
    connection.exec_driver_sql('UPDATE tasks SET position = id WHERE position IS NULL')

    # Completion date for tasks already done: last recorded move to "done".
    done = connection.exec_driver_sql("SELECT id, title FROM tasks WHERE status = 'done' AND completed_at = ''").all()
    for task_id, title in done:
        moment = ''
        for created_at, changes in connection.exec_driver_sql(
                "SELECT created_at, changes FROM task_activity WHERE task_id = ? ORDER BY id DESC", (task_id,)).all():
            try: items = json.loads(changes)
            except ValueError: continue
            if any(item.get('field') == 'status' and item.get('new') == 'done' for item in items):
                moment = created_at; break
        if not moment:
            row = connection.exec_driver_sql(
                "SELECT created_at FROM history WHERE task_title = ? AND new_status = 'done' ORDER BY id DESC LIMIT 1", (title,)).first()
            moment = row[0] if row else ''
        if moment:
            connection.exec_driver_sql('UPDATE tasks SET completed_at = ? WHERE id = ?', (moment, task_id))

    # Runrun.it was retired: archive whatever is left in its columns, then drop them.
    connection.exec_driver_sql('CREATE TABLE IF NOT EXISTS legacy_runrun_archive '
        '(id INTEGER PRIMARY KEY, source TEXT NOT NULL, record_id INTEGER NOT NULL, content TEXT NOT NULL)')
    for table, names in RUNRUN_COLUMNS.items():
        present = [name for name in names if name in columns(connection, table)]
        if not present:
            continue
        selected = ', '.join(present)
        for row in connection.exec_driver_sql(f'SELECT id, {selected} FROM {table}').all():
            values = {name: value for name, value in zip(present, row[1:]) if value not in (None, '')}
            if values:
                connection.exec_driver_sql('INSERT INTO legacy_runrun_archive (source, record_id, content) VALUES (?, ?, ?)',
                    (table, row[0], json.dumps(values, ensure_ascii=False)))
        for name in present:
            connection.exec_driver_sql(f'ALTER TABLE {table} DROP COLUMN {name}')

    connection.exec_driver_sql('CREATE INDEX IF NOT EXISTS ix_entries_task_id ON entries (task_id)')
    connection.exec_driver_sql('CREATE INDEX IF NOT EXISTS ix_entries_work_date ON entries (work_date)')
    connection.exec_driver_sql('CREATE INDEX IF NOT EXISTS ix_tasks_status ON tasks (status)')


def projects_and_workflow(connection):
    """Project status, priority and dates; WIP limit and forgotten-timer reminder."""
    add = {
        'projects': (('status', "VARCHAR NOT NULL DEFAULT 'active'"), ('priority', "VARCHAR NOT NULL DEFAULT 'medium'"),
                     ('start_date', "VARCHAR NOT NULL DEFAULT ''"), ('due_date', "VARCHAR NOT NULL DEFAULT ''")),
        'workspace_settings': (('wip_limit', 'INTEGER NOT NULL DEFAULT 0'), ('timer_reminder_hours', 'INTEGER NOT NULL DEFAULT 3')),
    }
    for table, definitions in add.items():
        existing = columns(connection, table)
        for name, kind in definitions:
            if name not in existing:
                connection.exec_driver_sql(f'ALTER TABLE {table} ADD COLUMN {name} {kind}')
    # A project whose every task is done (and has at least one) starts as "done".
    connection.exec_driver_sql("""UPDATE projects SET status='done' WHERE status='active'
        AND EXISTS (SELECT 1 FROM tasks WHERE tasks.project_id=projects.id)
        AND NOT EXISTS (SELECT 1 FROM tasks WHERE tasks.project_id=projects.id AND tasks.status<>'done')""")


def app_rename(connection):
    """João RunIt: a board still named after the old defaults takes the new app name."""
    connection.exec_driver_sql("UPDATE workspace_settings SET board_name = ? WHERE lower(trim(board_name)) IN ('project-board', 'project board')", ('João RunIt',))


def fixed_app_name(connection):
    """The app name is no longer customizable: every board shows João RunIt."""
    connection.exec_driver_sql("UPDATE workspace_settings SET board_name = ?", ('João RunIt',))


MIGRATIONS = ((1, 'legacy_columns', legacy_columns), (2, 'reference_integrity', reference_integrity), (3, 'interface_preferences', interface_preferences), (4, 'trash_items', trash_items), (5, 'automatic_backup_settings', automatic_backup_settings), (6, 'task_activity', task_activity), (7, 'jira_tables', jira_tables), (8, 'jira_refinements', jira_refinements), (9, 'jira_reconciliation', jira_reconciliation), (10, 'background_jobs', background_jobs), (11, 'jira_epic_projects', jira_epic_projects), (12, 'time_tracking_and_cleanup', time_tracking_and_cleanup), (13, 'projects_and_workflow', projects_and_workflow), (14, 'app_rename', app_rename), (15, 'fixed_app_name', fixed_app_name))


def migrate(engine):
    with engine.connect() as connection:
        connection.exec_driver_sql('BEGIN IMMEDIATE')
        try:
            connection.exec_driver_sql('CREATE TABLE IF NOT EXISTS schema_migrations '
                '(version INTEGER PRIMARY KEY, name TEXT NOT NULL, applied_at TEXT NOT NULL)')
            applied = dict(connection.exec_driver_sql('SELECT version, name FROM schema_migrations').all())
            expected = {version: name for version, name, _ in MIGRATIONS}
            if any(expected.get(version) != name for version, name in applied.items()):
                raise RuntimeError('Database schema is incompatible with this application version.')
            Base.metadata.create_all(connection)
            for version, name, upgrade in MIGRATIONS:
                if version not in applied:
                    upgrade(connection)
                    connection.exec_driver_sql('INSERT INTO schema_migrations VALUES (?, ?, ?)',
                        (version, name, datetime.now(timezone.utc).isoformat()))
            connection.commit()
        except Exception:
            connection.rollback()
            raise


@asynccontextmanager
async def lifespan(app):
    migrate(db.engine)
    from app.sync_jobs import recover_interrupted
    recover_interrupted()
    import asyncio
    from app.automatic_backup import backup_loop
    worker=asyncio.create_task(backup_loop())
    try:
        yield
    finally:
        worker.cancel()
        try: await worker
        except asyncio.CancelledError: pass
