"""Validation contracts used by the API and backup format."""

from datetime import date
from typing import Literal, get_args
from pydantic import BaseModel, Field, model_validator, field_validator


class AutomaticBackupInput(BaseModel):
    enabled: bool = False
    interval_hours: Literal[1,6,12,24,168] = 24
    retention: int = Field(default=7,ge=1,le=30)
    directory: str = Field(default='',max_length=500)


class TaskFilterInput(BaseModel):
    query: str = Field(default='',max_length=200)
    project: str = Field(default='',max_length=20)
    priority: Literal['','low','medium','high','critical'] = ''
    status: Literal['','todo','doing','waiting','done'] = ''
    labelFilter: str = Field(default='',max_length=20)
    assigneeFilter: str = Field(default='',max_length=80)
    specialFilter: Literal['','mine','overdue','pending_runrun','pending_jira'] = ''

class SavedFilterInput(TaskFilterInput):
    id: str = Field(min_length=1,max_length=80)
    name: str = Field(min_length=1,max_length=60,pattern=r'.*\S.*')

class InterfacePreferencesInput(BaseModel):
    navGroups: dict[Literal['Trabalho','Acompanhamento','Configurações'],bool] = Field(default_factory=dict,max_length=3)
    favorites: list[str] = Field(default_factory=list,max_length=14)
    cardFields: dict[Literal['assignee','due','estimate','labels','integrations','checklist','comments'],bool] = Field(default_factory=dict,max_length=7)
    cardMode: Literal['compact','detailed'] = 'detailed'
    density: Literal['compact','comfortable'] = 'comfortable'
    dashboardHidden: list[str] = Field(default_factory=list,max_length=9)
    dashboardOrder: list[str] = Field(default_factory=list,max_length=9)

    @field_validator('favorites')
    @classmethod
    def valid_favorites(cls,values):
        if len(values)!=len(set(values)) or any(value not in get_args(cls.model_fields['page'].annotation) for value in values):raise ValueError('Favoritos inválidos.')
        return values

    @field_validator('dashboardHidden','dashboardOrder')
    @classmethod
    def valid_dashboard(cls,values):
        allowed={'Projetos ativos','Concluídas','Em andamento','Em aguardo','Horas registradas','Atrasadas','Tarefas por prioridade','Horas por projeto','Progresso do trabalho'}
        if len(values)!=len(set(values)) or any(value not in allowed for value in values):raise ValueError('Painéis inválidos.')
        return values

    page: Literal['Dashboard', 'Projetos', 'Quadro Kanban', 'Calendário', 'Tarefas', 'Etiquetas', 'Horas registradas', 'Relatórios', 'Histórico', 'Arquivados', 'Lixeira', 'Integrações', 'Sincronizações', 'Revisão diária'] = 'Dashboard'
    collapsed: bool = False
    query: str = Field(default='', max_length=200)
    project: str = Field(default='', max_length=20)
    priority: Literal['', 'low', 'medium', 'high', 'critical'] = ''
    status: Literal['', 'todo', 'doing', 'waiting', 'done'] = ''
    labelFilter: str = Field(default='', max_length=20)
    assigneeFilter: str = Field(default='',max_length=80)
    specialFilter: Literal['','mine','overdue','pending_runrun','pending_jira'] = ''
    savedFilters: list[SavedFilterInput] = Field(default_factory=list,max_length=30)
    calendarView: Literal['month', 'week'] = 'month'
    sections: dict[str, bool] = Field(default_factory=dict, max_length=30)


class ProfileInput(BaseModel):
    display_name: str = Field(min_length=1, max_length=80, pattern=r'.*\S.*')

class SettingsInput(BaseModel):
    board_name: str = Field(min_length=1, max_length=40, pattern=r'.*\S.*')
    theme: Literal['azul','verde','roxo','terracota','grafite'] = 'azul'
    appearance: Literal['light','dark'] = 'light'
    notifications_enabled: bool = True

class TimerInput(BaseModel): task_id: int
class TaskDeadlineInput(BaseModel):
    due_date: date | None = None
class ProjectInput(BaseModel):
    name: str = Field(min_length=1, max_length=120, pattern=r'.*\S.*')
    description: str = Field(default='', max_length=2000)
class TaskInput(BaseModel):
    title: str = Field(min_length=1, max_length=200, pattern=r'.*\S.*')
    project_id: int
    status: Literal['todo','doing','waiting','done'] = 'todo'
    priority: Literal['critical','high','medium','low'] = 'medium'
    assignee: str = Field(min_length=1, max_length=80, pattern=r'.*\S.*')
    due_date: date | None = None
    estimated_hours: float = Field(default=0, ge=0, le=100000)
    recurrence: Literal['none','daily','weekly','monthly'] = 'none'
    recurrence_end: date | None = None
    label_ids: list[int] = []
    dependency_ids: list[int] = []
class EntryInput(BaseModel):
    task_id: int
    hours: float = Field(gt=0, le=24)
    note: str = Field(default='', max_length=1000)
    work_date: date | None = None
class ChecklistInput(BaseModel): title: str = Field(min_length=1, max_length=200, pattern=r'.*\S.*')
class ChecklistUpdate(ChecklistInput): is_done: bool
class CommentInput(BaseModel):
    author: str = Field(min_length=1, max_length=80, pattern=r'.*\S.*')
    content: str = Field(min_length=1, max_length=4000, pattern=r'.*\S.*')
class LabelInput(BaseModel):
    name: str = Field(min_length=1, max_length=40, pattern=r'.*\S.*')
    color: str = Field(pattern=r'^#[0-9A-Fa-f]{6}$')
class AttachmentInput(BaseModel):
    original_name: str = Field(min_length=1, max_length=255, pattern=r'.*\S.*')
    content_base64: str
class RunrunCredentialsInput(BaseModel):
    app_key: str = Field(min_length=1, max_length=500, pattern=r'.*\S.*')
    user_token: str = Field(min_length=1, max_length=500, pattern=r'.*\S.*')
class RunrunImportInput(BaseModel):
    board_id: int = Field(gt=0)
    board_name: str = Field(default='', max_length=200)
    task_ids: list[int] | None = None
    update_fields: list[Literal['title','status','due_date','estimated_hours','assignee','priority']] = ['title','status','due_date','estimated_hours','assignee','priority']
class RunrunPreviewInput(BaseModel):
    board_id: int = Field(gt=0)
    include_completed: bool = False
    incremental: bool = False
class RunrunLinkInput(BaseModel):
    task_id: int = Field(gt=0)
    board_id: int = Field(gt=0)
    board_name: str = Field(default='', max_length=200)
    runrunit_task_id: int = Field(gt=0)
class RunrunStatusMappingInput(BaseModel):
    enabled: bool = False
    todo_stage_id: int | None = Field(default=None,gt=0)
    doing_stage_id: int | None = Field(default=None,gt=0)
    waiting_stage_id: int | None = Field(default=None,gt=0)
    done_stage_id: int | None = Field(default=None,gt=0)
class RunrunUserMappingInput(BaseModel):
    user_id: str = Field(default='',max_length=200)
    user_name: str = Field(default='',max_length=200)
class RunrunAutomationInput(BaseModel):
    auto_sync_hours: bool = False

class BackupProject(BaseModel):
    id: int = Field(gt=0); name: str = Field(min_length=1,max_length=120); description: str = Field(default='',max_length=2000); is_archived: bool = False; runrunit_id: int | None = None
class BackupTask(BaseModel):
    id: int = Field(gt=0); title: str = Field(min_length=1,max_length=200); project_id: int = Field(gt=0); status: Literal['todo','doing','waiting','done']; priority: Literal['critical','high','medium','low']; assignee: str = Field(min_length=1,max_length=80); due_date: str = Field(default='',pattern=r'^$|^\d{4}-\d{2}-\d{2}$'); estimated_hours: float = Field(ge=0,le=100000); is_archived: bool = False; recurrence: Literal['none','daily','weekly','monthly'] = 'none'; recurrence_end: str = Field(default='',pattern=r'^$|^\d{4}-\d{2}-\d{2}$'); runrunit_id: int | None = None; runrunit_board_id: int | None = None; runrunit_task_title: str = ''; runrunit_board_name: str = ''; runrunit_origin: str = ''; runrunit_last_synced_status: str = ''; runrunit_status_error: str = ''; runrunit_snapshot: str = ''
class BackupChecklistItem(BaseModel):
    id: int = Field(gt=0); task_id: int = Field(gt=0); title: str = Field(min_length=1,max_length=200); is_done: bool = False; created_at: str
class BackupComment(BaseModel):
    id: int = Field(gt=0); task_id: int = Field(gt=0); author: str = Field(min_length=1,max_length=80); content: str = Field(min_length=1,max_length=4000); created_at: str
class BackupLabel(BaseModel):
    id: int = Field(gt=0); name: str = Field(min_length=1,max_length=40); color: str = Field(pattern=r'^#[0-9A-Fa-f]{6}$')
class BackupTaskLabel(BaseModel): id: int = Field(gt=0); task_id: int = Field(gt=0); label_id: int = Field(gt=0)
class BackupTaskDependency(BaseModel): id: int = Field(gt=0); task_id: int = Field(gt=0); depends_on_id: int = Field(gt=0)
class BackupAttachment(BaseModel):
    id: int = Field(gt=0); task_id: int = Field(gt=0); original_name: str = Field(min_length=1,max_length=255); stored_name: str = Field(min_length=1,max_length=255); size: int = Field(ge=0,le=20*1024*1024); created_at: str; content_base64: str = ''
class BackupEntry(BaseModel):
    id: int = Field(gt=0); task_id: int = Field(gt=0); task_title: str = Field(min_length=1,max_length=200); hours: float = Field(gt=0,le=24); note: str = Field(default='',max_length=1000); created_at: str; runrunit_synced_at: str | None = None; runrunit_work_period_id: int | None = None; runrunit_sync_attempted_at: str | None = None; runrunit_sync_error: str = ''
class BackupHistory(BaseModel):
    id: int = Field(gt=0); task_title: str = Field(min_length=1,max_length=200); old_status: Literal['todo','doing','waiting','done']; new_status: Literal['todo','doing','waiting','done']; created_at: str
class BackupTimer(BaseModel):
    id: int = Field(gt=0); task_id: int = Field(gt=0); started_at: str; elapsed_seconds: float = Field(ge=0); paused_at: str | None = None

class TrashSnapshot(BaseModel):
    task: BackupTask | None = None
    project: BackupProject | None = None
    checklist_items: list[BackupChecklistItem] = []
    comments: list[BackupComment] = []
    attachments: list[BackupAttachment] = []
    task_labels: list[BackupTaskLabel] = []
    task_dependencies: list[BackupTaskDependency] = []

class BackupTrashItem(BaseModel):
    id: int = Field(gt=0)
    kind: Literal['task','project']
    original_id: int = Field(gt=0)
    title: str = Field(min_length=1,max_length=200)
    deleted_at: str
    snapshot: TrashSnapshot

    @model_validator(mode='after')
    def valid_snapshot(self):
        row = getattr(self.snapshot,self.kind)
        other = self.snapshot.project if self.kind=='task' else self.snapshot.task
        if row is None or row.id != self.original_id or other is not None:
            raise ValueError('Identificador do item da lixeira inválido.')
        children = self.snapshot.checklist_items + self.snapshot.comments + self.snapshot.attachments + self.snapshot.task_labels
        if self.kind=='project' and (children or self.snapshot.task_dependencies):
            raise ValueError('Conteúdo da lixeira inválido para projeto.')
        if any(child.task_id != self.original_id for child in children):
            raise ValueError('Vínculo do item da lixeira inválido.')
        if any(self.original_id not in (link.task_id,link.depends_on_id) or link.task_id==link.depends_on_id for link in self.snapshot.task_dependencies):
            raise ValueError('Dependência da lixeira inválida.')
        if len({link.label_id for link in self.snapshot.task_labels}) != len(self.snapshot.task_labels):
            raise ValueError('Etiquetas duplicadas na lixeira.')
        return self
class BackupTaskActivity(BaseModel):
    id: int = Field(gt=0)
    task_id: int = Field(gt=0)
    task_title: str
    actor: str
    action: str
    changes: str
    created_at: str

    @model_validator(mode='after')
    def valid_changes(self):
        import json
        try:
            changes=json.loads(self.changes)
        except (ValueError, TypeError):
            raise ValueError('Histórico de alterações inválido.')
        if not isinstance(changes,list) or any(not isinstance(item,dict) or
                not isinstance(item.get('field'),str) or not {'old','new'} <= item.keys()
                for item in changes):
            raise ValueError('Histórico de alterações inválido.')
        return self

class BackupJiraLink(BaseModel):
    task_id:int=Field(gt=0)
    site:str
    issue_key:str=Field(pattern=r'^[A-Z][A-Z0-9_]*-\d+$')
    summary:str
    origin:Literal['linked','imported']='linked'
    project_key:str=''
    snapshot:str='{}'
    last_status:str=''
    status_error:str=''
    @field_validator('snapshot')
    @classmethod
    def valid_snapshot(cls,value):
        import json
        if not isinstance(json.loads(value),dict):raise ValueError('Snapshot Jira inválido.')
        return value
class BackupJiraProject(BaseModel):
    id:int=Field(gt=0)
    site:str
    project_key:str=Field(pattern=r'^[A-Z][A-Z0-9_]*$')
    project_id:int=Field(gt=0)
class BackupJiraPreferences(BaseModel):
    id:Literal[1]=1
    content:str='{}'
    @field_validator('content')
    @classmethod
    def valid_content(cls,value):
        import json
        if not isinstance(json.loads(value),dict):raise ValueError('Preferências Jira inválidas.')
        return value
class BackupJiraLog(BaseModel):
    id:int=Field(gt=0)
    operation:str
    status:str
    message:str
    created_at:str
class BackupJiraWorklog(BaseModel):
    entry_id:int=Field(gt=0)
    task_id:int=Field(gt=0)
    site:str
    issue_key:str=Field(pattern=r'^[A-Z][A-Z0-9_]*-\d+$')
    state:Literal['sent','failed','uncertain']
    worklog_id:str=''
    error:str=''
    attempted_at:str
    reference:str=''
    requested_seconds:int=Field(default=0,ge=0)
    requested_started:str=''
    note_hash:str=''
    checked_at:str=''
class BackupPayload(BaseModel):
    format_version: Literal[1]
    exported_at: str
    profile: ProfileInput | None = None
    settings: SettingsInput = SettingsInput(board_name='project-board')
    jira_links:list[BackupJiraLink]=[]
    jira_worklogs:list[BackupJiraWorklog]=[]
    jira_projects:list[BackupJiraProject]=[]
    jira_preferences:list[BackupJiraPreferences]=Field(default_factory=list,max_length=1)
    jira_logs:list[BackupJiraLog]=[]
    task_activity: list[BackupTaskActivity] = []
    trash_items: list[BackupTrashItem] = []
    projects: list[BackupProject] = []; tasks: list[BackupTask] = []; checklist_items: list[BackupChecklistItem] = []; comments: list[BackupComment] = []; labels: list[BackupLabel] = []; task_labels: list[BackupTaskLabel] = []; task_dependencies: list[BackupTaskDependency] = []; attachments: list[BackupAttachment] = []; entries: list[BackupEntry] = []; history: list[BackupHistory] = []; active_timers: list[BackupTimer] = []
