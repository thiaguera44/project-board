"""Shared database and local storage configuration."""
import os
from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine

data_dir = os.getenv('PROJECT_BOARD_DATA_DIR')
database_path = Path(data_dir) / 'project_board.db' if data_dir else Path(__file__).resolve().parents[1] / 'project_board.db'
database_path.parent.mkdir(parents=True, exist_ok=True)
attachments_dir = database_path.parent / 'attachments'
attachments_dir.mkdir(parents=True, exist_ok=True)


@event.listens_for(Engine, 'connect')
def sqlite_pragmas(dbapi_connection, _record):
    """Tune every SQLite connection for a desktop app with background threads.

    WAL lets reads continue while the backup or sync threads write; busy_timeout
    waits for a short lock instead of failing with "database is locked".
    """
    module = type(dbapi_connection).__module__
    if not module.startswith(('sqlite3', 'pysqlite')):
        return
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute('PRAGMA busy_timeout=5000')
        cursor.execute('PRAGMA journal_mode=WAL')  # ignored by in-memory databases
        cursor.execute('PRAGMA synchronous=NORMAL')
    finally:
        cursor.close()


engine = create_engine(os.getenv('DATABASE_URL', f"sqlite:///{database_path.as_posix()}"), connect_args={'check_same_thread': False})

from app.jira import JiraCredentialStore
jira_credentials=JiraCredentialStore(database_path.parent/'jira_credentials.dat')
