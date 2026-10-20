import unittest
from datetime import date
from app import main
from app.schemas import EntryInput,TaskInput
from app.routers.time_review import review
from app.routers.jira_management import send_hours,SendInput
import test_jira
import test_runrunit

class DailyReviewTests(unittest.TestCase):
    def setUp(self):test_jira.JiraTests.setUp(self)
    def tearDown(self):test_jira.JiraTests.tearDown(self)
    def test_date_totals_missing_hours_and_sent_edit_guard(self):
        main.create_entry(EntryInput(task_id=self.task['id'],hours=2,note='Outro dia',work_date=date(2026,10,2)))
        main.create_task(TaskInput(title='Em andamento',assignee='Ana',project_id=self.task['project_id'],status='doing'))
        result=review(date(2026,10,1));self.assertEqual(result['hours'],1.5);self.assertEqual(len(result['entries']),1)
        self.assertEqual(result['without_hours'][0]['title'],'Em andamento');self.assertTrue(result['entries'][0]['editable'])
        send_hours(SendInput(entry_ids=[self.entry['id']]))
        result=review(date(2026,10,1));self.assertFalse(result['entries'][0]['editable']);self.assertEqual(result['entries'][0]['integrations'][0]['state'],'sent')
    def test_jira_sends_only_selected_and_empty_selection_sends_nothing(self):
        other=main.create_entry(EntryInput(task_id=self.task['id'],hours=2))
        self.assertEqual(send_hours(SendInput(entry_ids=[]))['sent'],0)
        self.assertEqual(send_hours(SendInput(entry_ids=[self.entry['id']]))['sent'],1)
        self.assertEqual(self.remote.add_worklog.call_count,1)
        self.assertEqual([row['id'] for row in main.board()['entries'] if row.get('jira_state')=='pending'],[other['id']])

class RunrunSelectionTests(unittest.TestCase):
    def setUp(self):test_runrunit.RunrunIntegrationTest.setUp(self)
    def tearDown(self):test_runrunit.RunrunIntegrationTest.tearDown(self)
    def test_runrun_selection_leaves_other_hours_pending(self):
        main.import_runrun_board(main.RunrunImportInput(board_id=7,board_name='Operações'))
        task=main.board()['tasks'][0]
        first=main.create_entry(EntryInput(task_id=task['id'],hours=1));main.create_entry(EntryInput(task_id=task['id'],hours=2))
        self.assertEqual(main.send_runrun_hours(entry_ids=[])['sent'],0)
        self.assertEqual(main.send_runrun_hours(entry_ids=[first['id']])['sent'],1)
        self.assertEqual(len(self.client.sent),1)
        self.assertEqual(sum(not entry['runrunit_synced_at'] for entry in main.board()['entries']),1)
