import json
from datetime import date
from unittest.mock import patch
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import main,database as db
from app.models import Task,JiraLink,JiraProjectLink,JiraPreferences,ChecklistItem,Entry,TaskDependency,TrashItem
from app.schemas import TaskInput,EntryInput,BackupPayload,TimerInput
from app.routers import jira,jira_management as management,trash
from app.jira_service import preferences,sync_status
from app.jira import JiraClient,JiraError
import test_jira
import unittest

class JiraManagementTests(unittest.TestCase):
    def setUp(self):test_jira.JiraTests.setUp(self)
    def tearDown(self):test_jira.JiraTests.tearDown(self)
    def issue(self,key='ION-200',title='Importada',status='1',category='new'):
        return {'key':key,'fields':{'summary':title,'project':{'key':'ION','name':'Projeto Jira'},'status':{'id':status,'name':'Status Jira','statusCategory':{'key':category}},'duedate':'2026-10-20','timeoriginalestimate':7200,'assignee':{'displayName':'Ana'},'priority':{'id':'2'}}}
    def prepare(self):
        self.remote.issue.return_value=self.issue()
        self.remote.search.return_value=[self.issue(),self.issue('ION-201','Concluída','3','done')]
        self.remote.project_statuses.return_value=[{'id':str(i),'name':str(i)} for i in range(1,5)]
    def import_one(self):
        self.prepare();management.import_issues('ION',management.ImportInput(keys=['ION-200']))
        with Session(db.engine) as s:return s.scalar(select(JiraLink).where(JiraLink.origin=='imported')).task_id
    def test_selection_preview_reimport_and_conflicts(self):
        self.prepare()
        self.assertEqual(len(management.preview('ION')),1)
        self.assertEqual(len(management.preview('ION',True)),2)
        task_id=self.import_one()
        with Session(db.engine) as s:
            task=s.get(Task,task_id);task.title='Título local';s.add(ChecklistItem(task_id=task_id,title='Item',created_at='2026-10-01'));s.commit()
        # An unchanged Jira field must not overwrite local edits.
        management.import_issues('ION',management.ImportInput(keys=['ION-200']))
        with Session(db.engine) as s:self.assertEqual(s.get(Task,task_id).title,'Título local')
        self.remote.issue.return_value=self.issue(title='Título remoto')
        self.remote.search.return_value=[self.issue(title='Título remoto')]
        self.assertIn('title',management.preview('ION')[0]['conflicts'])
        management.import_issues('ION',management.ImportInput(keys=['ION-200'],fields=['title']))
        with Session(db.engine) as s:self.assertEqual(s.get(Task,task_id).title,'Título local')
        management.import_issues('ION',management.ImportInput(keys=['ION-200'],fields=['title'],overwrite_conflicts=True))
        with Session(db.engine) as s:
            self.assertEqual(s.get(Task,task_id).title,'Título remoto')
            self.assertEqual(s.get(Task,task_id).priority,'high')
            self.assertIsNotNone(s.scalar(select(ChecklistItem).where(ChecklistItem.task_id==task_id)))
            self.assertEqual(len(list(s.scalars(select(JiraLink).where(JiraLink.origin=='imported')))),1)
    def test_remove_import_preserves_manual_links_and_recovery(self):
        task_id=self.import_one()
        main.create_entry(EntryInput(task_id=task_id,hours=1))
        jira.link_task(self.task['id'],jira.LinkInput(issue_key='ION-200'))
        main.start_timer(TimerInput(task_id=task_id))
        with self.assertRaises(HTTPException):management.remove_imports('ION')
        main.discard_timer(task_id)
        self.assertEqual(management.remove_imports('ION')['removed'],1)
        with Session(db.engine) as s:
            self.assertIsNotNone(s.get(Task,self.task['id']))
            self.assertIsNotNone(s.get(JiraLink,task_id))
            self.assertIsNotNone(s.scalar(select(Entry).where(Entry.task_id==task_id)))
        with self.assertRaises(HTTPException):management.import_issues('ION',management.ImportInput(keys=['ION-200']))
        for item in sorted(trash.list_trash(),key=lambda row:row['kind']!='project'):trash.restore_trash(item['id'])
        with Session(db.engine) as s:self.assertEqual(s.get(JiraLink,task_id).origin,'imported')
    def test_batch_retry_unknown_and_multiple_local_links(self):
        self.remote.add_worklog.side_effect=JiraError('Sem resposta')
        result=management.send_hours(management.SendInput())
        self.assertEqual(result['sent'],0);self.assertEqual(len(result['errors']),1)
        self.assertEqual(management.hours()[0]['state'],'uncertain')
        self.remote.add_worklog.side_effect=None
        self.assertEqual(management.send_hours(management.SendInput())['sent'],0)
        extra=main.create_task(TaskInput(title='Segunda tarefa',assignee='Ana',project_id=self.task['project_id']))
        jira.link_task(extra['id'],jira.LinkInput(issue_key='ION-123'))
        main.create_entry(EntryInput(task_id=extra['id'],hours=.5,work_date=date(2026,9,30)))
        self.assertEqual(management.send_hours(management.SendInput(task_id=extra['id']))['sent'],1)
        self.assertEqual(self.remote.add_worklog.call_count,2)
    def test_mapping_transitions_required_fields_and_conflicting_locals(self):
        self.prepare();self.remote.issue.return_value=self.issue('ION-123')
        settings=management.PreferencesInput(mappings={'ION':management.Mapping(todo='1',doing='2',waiting='4',done='3',enabled=True)})
        management.put_preferences(settings)
        self.remote.transitions.return_value=[{'id':'20','to':{'id':'2'},'fields':{}}]
        updated=main.update_task(self.task['id'],TaskInput(title='Tarefa',assignee='Ana',project_id=self.task['project_id'],status='doing'))
        self.assertEqual(updated['status'],'doing');self.remote.transition.assert_called_once_with('ION-123','20')
        self.remote.transitions.return_value=[{'id':'20','to':{'id':'2'},'fields':{'resolution':{'required':True}}}]
        with self.assertRaises(HTTPException):sync_status(self.task['id'])
        self.assertEqual(self.remote.transition.call_count,1)
        other=main.create_task(TaskInput(title='Paralela',assignee='Ana',project_id=self.task['project_id']))
        jira.link_task(other['id'],jira.LinkInput(issue_key='ION-123'))
        with self.assertRaises(HTTPException):sync_status(self.task['id'])
    def test_timer_auto_sends_only_new_entry_and_backup_restores_preferences(self):
        self.prepare();management.put_preferences(management.PreferencesInput(auto_sync_hours=True))
        main.start_timer(TimerInput(task_id=self.task['id']));new=main.stop_timer(self.task['id'])
        self.assertEqual(self.remote.add_worklog.call_count,1)
        self.assertEqual(jira.task_status(self.task['id'])['pending'][0]['id'],self.entry['id'])
        main.restore_backup(BackupPayload.model_validate(main.export_backup()))
        self.assertTrue(preferences(self.remote.site)['auto_sync_hours'])
        with self.assertRaises(HTTPException):jira.send_entry(new['id'])
    def test_import_respects_dependencies_recurrence_and_site(self):
        task_id=self.import_one()
        with Session(db.engine) as s:
            s.add(TaskDependency(task_id=task_id,depends_on_id=self.task['id']));s.commit()
        self.remote.issue.return_value=self.issue(status='3',category='done')
        result=management.import_issues('ION',management.ImportInput(keys=['ION-200']))
        self.assertTrue(result['skipped'])
        with Session(db.engine) as s:self.assertEqual(s.get(Task,task_id).status,'todo')
        self.remote.site='https://other.atlassian.net'
        self.assertEqual(management.hours(),[])
        with self.assertRaises(HTTPException):jira.send_entry(self.entry['id'])
    def test_search_pagination_empty_transition_and_cache_isolation(self):
        remote=JiraClient('https://ionsistemas.atlassian.net','ana@example.com','token')
        with patch.object(remote,'request',side_effect=[{'issues':[self.issue()],'nextPageToken':'next'},{'issues':[self.issue('ION-201')],'isLast':True}]) as request:
            self.assertEqual(len(remote.search('ION','oferta')),2)
            self.assertEqual(request.call_args.args[2]['nextPageToken'],'next')
        with patch.object(remote,'request',side_effect=[{'issues':[],'nextPageToken':'same'},{'issues':[],'nextPageToken':'same'}]):
            with self.assertRaises(JiraError):remote.search('ION')
        with patch.object(remote,'request',return_value={'values':[{'key':'ION'}],'isLast':True}) as request:
            remote.projects(True);remote.projects();self.assertEqual(request.call_count,1)

    def test_defaults_ignored_fields_backup_and_mapping_validation(self):
        self.prepare();management.put_preferences(management.PreferencesInput(fallback_assignee='Nome local'))
        issue=self.issue();issue['fields']['assignee']=None
        self.remote.issue.return_value=issue
        management.import_issues('ION',management.ImportInput(keys=['ION-200']))
        with Session(db.engine) as s:
            link=s.scalar(select(JiraLink).where(JiraLink.origin=='imported'));task_id=link.task_id
            self.assertEqual(s.get(Task,task_id).assignee,'Nome local')
        issue=self.issue(title='Outro título');issue['fields']['timeoriginalestimate']=10800
        self.remote.issue.return_value=issue
        management.import_issues('ION',management.ImportInput(keys=['ION-200'],fields=['estimated_hours']))
        main.restore_backup(BackupPayload.model_validate(main.export_backup()))
        with Session(db.engine) as s:
            self.assertEqual(s.get(Task,task_id).title,'Importada')
            self.assertEqual(s.get(Task,task_id).estimated_hours,3)
            self.assertEqual(s.get(JiraLink,task_id).origin,'imported')
            self.assertEqual(json.loads(s.get(JiraLink,task_id).snapshot)['title'],'Importada')
        with self.assertRaises(HTTPException):management.put_preferences(management.PreferencesInput(mappings={'ION':management.Mapping(todo='999')}))
        with self.assertRaises(HTTPException):management.put_preferences(management.PreferencesInput(mappings={'ION':management.Mapping(todo='1',enabled=True)}))
