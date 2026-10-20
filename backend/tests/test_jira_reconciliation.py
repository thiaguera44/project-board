import unittest
from unittest.mock import patch
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app import main,database as db
from app.models import JiraWorklog
from app.jira import JiraError,JiraClient
from app.routers import jira,jira_reconciliation as check
import test_jira

class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        test_jira.JiraTests.setUp(self)
        self.remote.add_worklog.side_effect=JiraError('Sem resposta')
        with self.assertRaises(HTTPException):jira.send_entry(self.entry['id'])
        with Session(db.engine) as s:self.reference=s.get(JiraWorklog,self.entry['id']).reference
    def tearDown(self):test_jira.JiraTests.tearDown(self)
    def row(self,reference=None):
        row={'id':'99','started':'2026-10-01T12:00:00.000+0000','timeSpentSeconds':5400,'comment':{'type':'doc','content':[{'type':'paragraph','content':[{'type':'text','text':'Trabalho'}]}]},'author':{'displayName':'Ana'}}
        if reference:row['properties']=[{'key':'project-board-reference','value':{'reference':reference}}]
        return row
    def test_exact_identity_confirms_without_resending_even_after_backup(self):
        from app.schemas import BackupPayload
        main.restore_backup(BackupPayload.model_validate(main.export_backup()))
        self.remote.worklogs.return_value=[self.row(self.reference)]
        result=check.check_entry(self.entry['id']);self.assertTrue(result['resolved'])
        self.assertEqual(self.remote.add_worklog.call_count,1)
        with self.assertRaises(HTTPException):jira.send_entry(self.entry['id'])
    def test_similar_worklogs_require_explicit_confirmation(self):
        self.remote.worklogs.return_value=[self.row()]
        result=check.check_entry(self.entry['id']);self.assertFalse(result['resolved']);self.assertEqual(len(result['candidates']),1)
        with self.assertRaises(HTTPException):jira.send_entry(self.entry['id'])
        self.remote.worklog.return_value=self.row()
        self.assertTrue(check.confirm_entry(self.entry['id'],check.ConfirmationInput(worklog_id='99'))['resolved'])
        self.assertEqual(self.remote.add_worklog.call_count,1)
    def test_no_match_repeated_identity_and_changed_account_remain_blocked(self):
        self.remote.worklogs.return_value=[];self.assertFalse(check.check_entry(self.entry['id'])['resolved'])
        self.remote.worklogs.return_value=[self.row(self.reference),{**self.row(self.reference),'id':'100'}]
        self.assertFalse(check.check_entry(self.entry['id'])['resolved'])
        self.remote.site='https://other.atlassian.net'
        with self.assertRaises(HTTPException):check.check_entry(self.entry['id'])
    def test_manual_confirmation_rejects_wrong_payload_identity_and_reused_worklog(self):
        self.remote.worklog.return_value={**self.row(),'timeSpentSeconds':60}
        with self.assertRaises(HTTPException):check.confirm_entry(self.entry['id'],check.ConfirmationInput(worklog_id='99'))
        self.remote.worklog.return_value=self.row('another-reference')
        with self.assertRaises(HTTPException):check.confirm_entry(self.entry['id'],check.ConfirmationInput(worklog_id='99'))
        with Session(db.engine) as s:
            s.add(JiraWorklog(entry_id=900,task_id=self.task['id'],site=self.remote.site,issue_key='ION-123',state='sent',worklog_id='99',attempted_at='2026-10-01'));s.commit()
        self.remote.worklog.return_value=self.row()
        with self.assertRaises(HTTPException):check.confirm_entry(self.entry['id'],check.ConfirmationInput(worklog_id='99'))
    def test_client_pages_and_submission_property(self):
        remote=JiraClient(self.remote.site,'ana@example.com','test')
        with patch.object(remote,'request',side_effect=[{'startAt':0,'total':2,'worklogs':[self.row()]},{'startAt':1,'total':2,'worklogs':[{**self.row(),'id':'100'}]}]):self.assertEqual(len(remote.worklogs('ION-123')),2)
        with patch.object(remote,'request',return_value={'startAt':0,'total':3,'worklogs':[self.row()]}):
            with self.assertRaises(JiraError):remote.worklogs('ION-123')
        with patch.object(remote,'request',return_value={'id':'99'}) as request:
            remote.add_worklog('ION-123',60,'date','nota',reference='unique');self.assertEqual(request.call_args.args[2]['properties'][0]['value']['reference'],'unique')
