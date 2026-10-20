import unittest
import tempfile
import json
from pathlib import Path
from datetime import date
from unittest.mock import patch,MagicMock
from fastapi import HTTPException
from sqlalchemy.orm import Session
import test_core_flows
from app import main,database as db
from app.schemas import ProjectInput,TaskInput,EntryInput,BackupPayload
from app.jira import JiraError,JiraClient,JiraCredentialStore,normalize_site
from app.routers import jira
from app.models import JiraWorklog

class JiraTests(unittest.TestCase):
    def setUp(self):
        test_core_flows.CoreFlowsTest.setUp(self)
        self.temp=tempfile.TemporaryDirectory()
        folder=Path(self.temp.name)
        self.credentials=JiraCredentialStore(folder/'credentials.dat')
        self.credentials.save_connection('https://ionsistemas.atlassian.net','ana@example.com','test-token')
        self.patch=patch.object(db,'jira_credentials',self.credentials);self.patch.start()
        self.files=patch.object(db,'attachments_dir',folder/'attachments');self.files.start();db.attachments_dir.mkdir()
        project=main.create_project(ProjectInput(name='Teste'))
        self.task=main.create_task(TaskInput(title='Tarefa',project_id=project['id'],assignee='Ana'))
        self.remote=MagicMock(site='https://ionsistemas.atlassian.net')
        self.remote.issue.return_value={'key':'ION-123','fields':{'summary':'Tarefa remota'}}
        self.remote.add_worklog.return_value={'id':'99'}
        self.client_patch=patch.object(jira,'client',return_value=self.remote);self.client_patch.start()
        jira.link_task(self.task['id'],jira.LinkInput(issue_key='ion-123'))
        self.entry=main.create_entry(EntryInput(task_id=self.task['id'],hours=1.5,note='Trabalho',work_date=date(2026,10,1)))
    def tearDown(self):
        self.client_patch.stop();self.files.stop();self.patch.stop();self.temp.cleanup()
        test_core_flows.CoreFlowsTest.tearDown(self)
    def test_send_date_duplicate_and_backup(self):
        jira.send_entry(self.entry['id'])
        args=self.remote.add_worklog.call_args.args
        self.assertEqual(args,('ION-123',5400,'2026-10-01T12:00:00.000+0000','Trabalho'))
        self.assertTrue(self.remote.add_worklog.call_args.kwargs['reference'])
        with self.assertRaises(HTTPException):jira.send_entry(self.entry['id'])
        self.assertEqual(self.remote.add_worklog.call_count,1)
        main.restore_backup(BackupPayload.model_validate(main.export_backup()))
        with self.assertRaises(HTTPException):jira.send_entry(self.entry['id'])
        with self.assertRaises(HTTPException):main.update_entry(self.entry['id'],EntryInput(task_id=self.task['id'],hours=2))
        self.assertEqual(jira.task_status(self.task['id'])['pending'],[])
    def test_unknown_result_blocks_retry_and_old_backup(self):
        backup=main.export_backup()
        self.remote.add_worklog.side_effect=JiraError('Sem resposta')
        with self.assertRaises(HTTPException):jira.send_entry(self.entry['id'])
        main.restore_backup(BackupPayload.model_validate(backup))
        with self.assertRaises(HTTPException):jira.send_entry(self.entry['id'])
        self.assertEqual(self.remote.add_worklog.call_count,1)
    def test_rejected_request_can_be_retried(self):
        self.remote.add_worklog.side_effect=JiraError('Sem permissão',True)
        with self.assertRaises(HTTPException):jira.send_entry(self.entry['id'])
        self.remote.add_worklog.side_effect=None
        jira.send_entry(self.entry['id'])
        self.assertEqual(self.remote.add_worklog.call_count,2)
    def test_host_validation_and_payload(self):
        for site in ['http://ionsistemas.atlassian.net','https://evil.example','https://ionsistemas.atlassian.net.evil.example','https://user:pass@ionsistemas.atlassian.net']:
            with self.assertRaises(ValueError):normalize_site(site)
        self.assertEqual(normalize_site('https://ionsistemas.atlassian.net/jira/for-you'),'https://ionsistemas.atlassian.net')
        opener=MagicMock();response=opener.return_value.__enter__.return_value
        response.read.return_value=b'{"id":"123"}'
        remote=JiraClient('https://ionsistemas.atlassian.net','ana@example.com','test-token',opener=opener)
        remote.add_worklog('ION-123',60,'2026-10-01T12:00:00.000+0000','Anotação')
        request=opener.call_args.args[0];body=json.loads(request.data)
        self.assertEqual(body['timeSpentSeconds'],60)
        self.assertEqual(body['comment']['type'],'doc')
        self.assertIn('adjustEstimate=leave',request.full_url)
