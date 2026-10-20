import os
from pathlib import Path
import sys
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from app.schemas import (
    AttachmentInput, BackupPayload, ChecklistInput, ChecklistUpdate, CommentInput,
    EntryInput, LabelInput, ProfileInput, ProjectInput, RunrunAutomationInput, RunrunCredentialsInput, RunrunImportInput, RunrunLinkInput, RunrunPreviewInput, RunrunStatusMappingInput, RunrunUserMappingInput, SettingsInput, TaskInput, TimerInput,
)

bundle_root = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[2]))
web_dir = Path(os.getenv('PROJECT_BOARD_WEB_DIR', str(bundle_root / 'frontend' / 'dist')))
from app.migrations import lifespan

app = FastAPI(title='Project Board API', lifespan=lifespan)

@app.middleware('http')
async def desktop_origin_check(request: Request, call_next):
    if os.getenv('PROJECT_BOARD_DESKTOP') == '1' and request.method in {'POST', 'PUT', 'PATCH', 'DELETE'}:
        origin = request.headers.get('origin')
        if origin and origin != str(request.base_url).rstrip('/'):
            return JSONResponse({'detail': 'Origem não permitida'}, status_code=403)
    return await call_next(request)

@app.get('/')
def home():
    index = web_dir / 'index.html'
    return FileResponse(index) if index.is_file() else {'message':'Project Board API'}

@app.get('/timer')
def timer_window():
    page = web_dir / 'timer.html'
    if not page.is_file(): raise HTTPException(404,'Janela do cronômetro não encontrada')
    return FileResponse(page)

from app.routers.workspace import router as workspace_router
from app.routers.workspace import board, get_profile, update_profile, get_settings, update_settings
app.include_router(workspace_router)
from app.routers.trash import router as trash_router
app.include_router(trash_router)
from app.routers.runrun import router as runrun_router
from app.routers.runrun import runrun_client, add_runrun_log, runrun_rows, runrun_status, runrun_hour_records, runrun_history, configure_runrun, runrun_boards, runrun_users, save_runrun_user_mapping, save_runrun_automation, runrun_stages, get_runrun_status_mapping, save_runrun_status_mapping, sync_one_runrun_status, sync_runrun_statuses, imported_status, preview_runrun_board, link_runrun_task, unlink_runrun_task, import_runrun_board, remove_runrun_import, send_runrun_hours, sync_runrun_hours, retry_runrun_hours, sync_runrun_task_hours
app.include_router(runrun_router)
from app.routers.backup import router as backup_router
from app.routers.backup import export_backup, restore_backup
app.include_router(backup_router)
from app.routers.automatic_backup import router as automatic_backup_router
app.include_router(automatic_backup_router)
from app.routers.projects import router as projects_router
from app.routers.projects import save_project, create_project, update_project, delete_project, archive_project, restore_project
app.include_router(projects_router)
from app.routers.tasks import router as tasks_router
from app.routers.tasks import dependency_cycle, save_task, create_task, update_task, delete_task, archive_task, restore_task
app.include_router(tasks_router)
from app.routers.task_details import router as task_details_router
from app.routers.task_details import create_checklist_item, update_checklist_item, delete_checklist_item, create_comment, delete_comment, create_attachment, download_attachment, delete_attachment
app.include_router(task_details_router)
from app.routers.labels import router as labels_router
from app.routers.labels import save_label, create_label, update_label, delete_label
app.include_router(labels_router)
from app.routers.time_entries import router as time_entries_router
from app.routers.time_entries import save_entry, create_entry, update_entry, delete_entry, start_timer, timer_elapsed_seconds, pause_timer, resume_timer, stop_timer, discard_timer
app.include_router(time_entries_router)

if web_dir.is_dir():
    app.mount('/assets', StaticFiles(directory=web_dir / 'assets'), name='assets')

from app.routers.jira import router as jira_router
app.include_router(jira_router)
from app.routers.jira_management import router as jira_management_router
app.include_router(jira_management_router)
from app.routers.jira_reconciliation import router as jira_reconciliation_router
app.include_router(jira_reconciliation_router)
from app.routers.sync_center import router as sync_center_router
app.include_router(sync_center_router)
from app.routers.sync_jobs import router as sync_jobs_router
app.include_router(sync_jobs_router)

from app.routers.time_review import router as time_review_router
app.include_router(time_review_router)
