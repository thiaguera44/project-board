"""Shared database and local storage configuration."""
import os
from pathlib import Path
from sqlalchemy import create_engine
from app.runrunit import CredentialStore

data_dir = os.getenv('PROJECT_BOARD_DATA_DIR')
database_path = Path(data_dir) / 'project_board.db' if data_dir else Path(__file__).resolve().parents[1] / 'project_board.db'
database_path.parent.mkdir(parents=True, exist_ok=True)
attachments_dir = database_path.parent / 'attachments'
attachments_dir.mkdir(parents=True, exist_ok=True)
engine = create_engine(os.getenv('DATABASE_URL', f"sqlite:///{database_path.as_posix()}"), connect_args={'check_same_thread': False})

credential_store = CredentialStore(database_path.parent / 'runrunit_credentials.dat')

from app.jira import JiraCredentialStore
jira_credentials=JiraCredentialStore(database_path.parent/'jira_credentials.dat')
