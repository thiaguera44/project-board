import unittest
from unittest.mock import patch
from sqlalchemy.orm import Session
from app import database as db
from app.models import Task,JiraWorklog
from app.routers.sync_center import overview
import test_jira

class SyncCenterTests(unittest.TestCase):
    def setUp(self):test_jira.JiraTests.setUp(self)
    def tearDown(self):test_jira.JiraTests.tearDown(self)
    def test_shows_only_jira_state_from_local_history(self):
        with Session(db.engine) as s:
            task=s.get(Task,self.task['id'])
            s.add(JiraWorklog(entry_id=self.entry['id'],task_id=task.id,site=self.remote.site,issue_key='ION-123',state='uncertain',attempted_at='2026-10-07'));s.commit()
        result=overview();hours=[r for r in result['rows'] if r['kind']=='hours']
        self.assertEqual({r['provider']:r['state'] for r in hours},{'jira':'uncertain'})
        self.assertEqual([provider['id'] for provider in result['providers']],['jira'])
        self.remote.issue.assert_called_once() # only the link made in setUp
        self.remote.add_worklog.assert_not_called()
        self.assertFalse(next(r for r in hours if r['provider']=='jira')['sendable'])
        with Session(db.engine) as s:
            s.get(Task,self.task['id']).is_archived=True;s.commit()
        self.assertFalse(any(r['editable'] for r in overview()['rows']))
    def test_other_jira_site_is_shown_but_not_sendable(self):
        with patch('app.routers.jira.status',return_value={'configured':True,'site':'https://other.atlassian.net'}):
            rows=overview()['rows'];self.assertFalse(any(r['connected'] or r['sendable'] for r in rows))
