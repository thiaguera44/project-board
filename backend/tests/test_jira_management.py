import json
from datetime import date
from unittest.mock import patch
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import main,database as db
from app.models import Task,Project,JiraLink,JiraProjectLink,JiraPreferences,ChecklistItem,Entry,TaskDependency,TrashItem
from app.schemas import TaskInput,EntryInput,BackupPayload,TimerInput
from app.routers import jira,jira_management as management,trash
from app.jira_service import preferences,sync_status
from app.jira import JiraClient,JiraError
import test_jira
import unittest

class JiraManagementTests(unittest.TestCase):
    def setUp(self):
        test_jira.JiraTests.setUp(self)
        self.remote.issues.side_effect=lambda keys:[self.remote.issue(key) for key in keys]
        self.remote.epic_issues.side_effect=lambda key:[self.remote.issue(key)]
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
    def test_release_unavailable_link_allows_clean_reimport(self):
        task_id=self.import_one()
        with Session(db.engine) as s:
            task=s.get(Task,task_id);task.is_archived=True;s.commit()
        self.assertTrue(management.preview('ION')[0]['unavailable'])
        released=management.release_unavailable_links('ION','ION-200')
        self.assertEqual(released['removed'],1)
        with Session(db.engine) as s:
            self.assertIsNone(s.get(JiraLink,task_id));self.assertTrue(s.get(Task,task_id).is_archived)
        result=management.import_issues('ION',management.ImportInput(keys=['ION-200']))
        self.assertEqual(result['created'],1)
    def test_release_multiple_unavailable_links_in_one_operation(self):
        issues={key:self.issue(key,title) for key,title in [('ION-200','Primeira'),('ION-201','Segunda')]}
        self.remote.issue.side_effect=lambda key:issues[key]
        management.import_issues('ION',management.ImportInput(keys=list(issues)))
        with Session(db.engine) as s:
            for link in s.scalars(select(JiraLink).where(JiraLink.issue_key.in_(issues))):s.get(Task,link.task_id).is_archived=True
            s.commit()
        result=management.release_unavailable_links_batch('ION',management.ReleaseUnavailableInput(keys=['ION-200','ION-201']))
        self.assertEqual(result['removed'],2);self.assertEqual(result['released_keys'],['ION-200','ION-201']);self.assertEqual(result['skipped_keys'],[])
        with Session(db.engine) as s:self.assertEqual(list(s.scalars(select(JiraLink).where(JiraLink.issue_key.in_(issues)))),[])
    def test_release_unavailable_epic_project_link_preserves_archived_project(self):
        epic=self.issue('ION-100','Cliente | Implantação');epic['fields']['issuetype']={'name':'Épico','hierarchyLevel':1}
        child=self.issue('ION-200','Configurar ambiente');child['fields']['issuetype']={'name':'Tarefa','hierarchyLevel':0};child['fields']['parent']={'key':'ION-100','fields':{'summary':epic['fields']['summary'],'issuetype':epic['fields']['issuetype']}}
        self.remote.issue.side_effect=lambda issue_key:{'ION-100':epic,'ION-200':child}[issue_key]
        management.import_issues('ION',management.ImportInput(keys=['ION-100','ION-200'],group_by_epic=True))
        with Session(db.engine) as s:
            link=s.scalar(select(JiraProjectLink).where(JiraProjectLink.epic_key=='ION-100'));project=s.get(Project,link.project_id);project_id=project.id;project.is_archived=True;s.commit()
        released=management.release_unavailable_links('ION','ION-100')
        self.assertEqual(released['removed'],1)
        with Session(db.engine) as s:
            self.assertIsNone(s.scalar(select(JiraProjectLink).where(JiraProjectLink.epic_key=='ION-100')));self.assertTrue(s.get(Project,project_id).is_archived)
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
            self.assertIn('parent',request.call_args.args[2]['fields'])
            self.assertIn('issuetype',request.call_args.args[2]['fields'])
        with patch.object(remote,'request',side_effect=[{'issues':[],'nextPageToken':'same'},{'issues':[],'nextPageToken':'same'}]):
            with self.assertRaises(JiraError):remote.search('ION')
        with patch.object(remote,'request',return_value={'values':[{'key':'ION'}],'isLast':True}) as request:
            remote.projects(True);remote.projects();self.assertEqual(request.call_count,1)
        with patch.object(remote,'request',return_value={'issues':[],'isLast':True}) as request:
            remote.search('ION',include_completed=False)
            self.assertIn('statusCategory != Done',request.call_args.args[2]['jql'])

    def test_bulk_issue_fetch_uses_one_request_per_hundred_items(self):
        remote=JiraClient('https://ionsistemas.atlassian.net','ana@example.com','token')
        keys=[f'ION-{index}' for index in range(1,151)]
        with patch.object(remote,'request',side_effect=lambda path,method,body:{'issues':[self.issue(key) for key in keys if key in body['jql'] and (key+'"' in body['jql'])]}) as request:
            rows=remote.issues(keys)
        self.assertEqual([row['key'] for row in rows],keys);self.assertEqual(request.call_count,2)

    def test_preview_exposes_issue_type_and_parent_hierarchy(self):
        issue=self.issue();issue['fields']['issuetype']={'id':'10001','name':'Tarefa','subtask':False,'hierarchyLevel':0};issue['fields']['parent']={'key':'ION-100','fields':{'summary':'Cliente | Implantação','issuetype':{'name':'Épico'}}}
        self.remote.search.return_value=[issue]
        row=management.preview('ION')[0]
        self.assertEqual(row['issue_type'],'Tarefa')
        self.assertEqual(row['parent_key'],'ION-100')
        self.assertEqual(row['parent_summary'],'Cliente | Implantação')
        self.assertEqual(row['parent_type'],'Épico')

    def test_focused_epic_preview_avoids_full_project_search(self):
        epic=self.issue('IION-5553','Grifos');epic['fields']['project']={'key':'IION','name':'Implantação'};epic['fields']['issuetype']={'name':'Epic','hierarchyLevel':1}
        child=self.issue('IION-6000','Configurar cliente');child['fields']['project']=epic['fields']['project'];child['fields']['parent']={'key':'IION-5553','fields':{'summary':'Grifos','issuetype':epic['fields']['issuetype']}}
        self.remote.epic_issues.return_value=[epic,child];self.remote.epic_issues.side_effect=None
        rows=management.preview('IION',epic_key='IION-5553',incremental=False)
        self.assertEqual([row['key'] for row in rows],['IION-5553','IION-6000']);self.remote.search.assert_not_called();self.remote.epic_issues.assert_called_once_with('IION-5553')

    def test_import_groups_tasks_by_epic_and_preserves_existing_task(self):
        epic=self.issue('ION-100','Cliente | Implantação');epic['fields']['issuetype']={'name':'Épico','hierarchyLevel':1}
        child=self.issue('ION-200','Configurar ambiente');child['fields']['issuetype']={'name':'Tarefa','hierarchyLevel':0};child['fields']['parent']={'key':'ION-100','fields':{'summary':epic['fields']['summary'],'issuetype':epic['fields']['issuetype']}}
        self.remote.issue.side_effect=lambda issue_key: {'ION-100':epic,'ION-200':child}[issue_key]
        first=management.import_issues('ION',management.ImportInput(keys=['ION-200']))
        self.assertEqual(first['created'],1)
        with Session(db.engine) as s:
            task=s.scalar(select(Task).where(Task.title=='Configurar ambiente'));task_id=task.id;original_project=task.project_id
            s.add(ChecklistItem(task_id=task_id,title='Não perder',created_at='2026-10-01'));s.commit()
        result=management.import_issues('ION',management.ImportInput(keys=['ION-100','ION-200'],group_by_epic=True))
        self.assertEqual(result['projects_created'],1);self.assertEqual(result['tasks_moved'],1);self.assertEqual(result['created'],0)
        with Session(db.engine) as s:
            task=s.get(Task,task_id);epic_link=s.scalar(select(JiraProjectLink).where(JiraProjectLink.epic_key=='ION-100'))
            self.assertNotEqual(task.project_id,original_project);self.assertEqual(task.project_id,epic_link.project_id)
            self.assertEqual(s.get(Project,epic_link.project_id).name,'Cliente | Implantação')
            self.assertIsNotNone(s.scalar(select(ChecklistItem).where(ChecklistItem.task_id==task_id)))
            self.assertIsNone(s.scalar(select(JiraLink).where(JiraLink.issue_key=='ION-100')))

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
