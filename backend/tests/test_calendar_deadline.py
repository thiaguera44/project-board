import unittest
import test_core_flows
from datetime import date
from fastapi import HTTPException
from app import main
from app.schemas import ProjectInput,TaskInput,TaskDeadlineInput
from app.routers.tasks import update_task_deadline
from app.routers.task_details import task_history

class CalendarDeadlineTests(unittest.TestCase):
    setUp=test_core_flows.CoreFlowsTest.setUp
    tearDown=test_core_flows.CoreFlowsTest.tearDown

    def test_deadline_only_update_and_history(self):
        project=main.create_project(ProjectInput(name='Teste'))
        task=main.create_task(TaskInput(title='Entrega',project_id=project['id'],assignee='Ana',status='doing',estimated_hours=3))
        changed=update_task_deadline(task['id'],TaskDeadlineInput(due_date=date(2026,10,9)))
        self.assertEqual(changed['status'],'doing')
        self.assertEqual(changed['estimated_hours'],3)
        self.assertEqual(changed['due_date'],'2026-10-09')
        self.assertEqual(task_history(task['id'])[0]['changes'],[{'field':'due_date','old':'','new':'2026-10-09'}])
        main.archive_task(task['id'])
        with self.assertRaises(HTTPException): update_task_deadline(task['id'],TaskDeadlineInput(due_date=date(2026,10,10)))

    def test_recurrence_end_is_respected(self):
        project=main.create_project(ProjectInput(name='Teste'))
        task=main.create_task(TaskInput(title='Entrega',project_id=project['id'],assignee='Ana',due_date=date(2026,10,9),recurrence='weekly',recurrence_end=date(2026,10,20)))
        for value in (None,date(2026,10,21)):
            with self.assertRaises(HTTPException): update_task_deadline(task['id'],TaskDeadlineInput(due_date=value))
        self.assertEqual(main.board()['tasks'][0]['due_date'],'2026-10-09')
