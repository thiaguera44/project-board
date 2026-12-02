"""Two-way status sync: mapped Jira statuses, epics <-> projects, hand-made links and conflicts."""
import json
import unittest
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app import database as db, main
from app.jira_service import (choose_project_status, choose_task_status, local_project_status, local_task_status, save_preferences, preferences,
                              sync_project_status, sync_status, task_status_options)
from app.jira_refresh import keep_local, refresh_linked, resolve_project
from app.models import JiraLink, JiraProjectLink, Project, Task
from app.routers import jira_management as management
from app.schemas import ProjectInput
import test_jira_management as tjm

SITE = 'https://ionsistemas.atlassian.net'
# Jira statuses of the IION board: 10 Pronto para Implantação (new), 11 Aguardando Requisitos (new),
# 12 Paralisado (indeterminate), 13 Em Implantação (indeterminate), 14 Done (done)
MAPPING = {'todo': '10', 'doing': '13', 'waiting': '12', 'done': '14', 'enabled': True,
           'incoming': {'11': 'waiting', '12': 'waiting'},
           'epic': {'planned': '10', 'active': '13', 'waiting': '12', 'done': '14'},
           'epic_incoming': {'11': 'waiting', '12': 'waiting'}, 'epic_enabled': True}


CATEGORY = {'10': 'new', '11': 'new', '12': 'indeterminate', '13': 'indeterminate', '14': 'done'}
NAMES = {'10': 'Pronto para Implantação', '11': 'Aguardando Requisitos', '12': 'Paralisado', '13': 'Em Implantação', '14': 'Done'}


def status(id_, category=None):
    return {'id': id_, 'name': id_, 'statusCategory': {'key': category or CATEGORY.get(id_, 'new')}}


def named(id_):
    return {'id': id_, 'name': NAMES[id_], 'statusCategory': {'key': CATEGORY[id_]}}


class MappingTests(unittest.TestCase):
    def test_many_jira_statuses_can_land_in_one_local_column(self):
        self.assertEqual(local_task_status(status('11', 'new'), MAPPING), 'waiting')
        self.assertEqual(local_task_status(status('12', 'indeterminate'), MAPPING), 'waiting')
        self.assertEqual(local_task_status(status('13', 'indeterminate'), MAPPING), 'doing')
        self.assertEqual(local_task_status(status('99', 'done'), MAPPING), 'done')  # unknown status: by category
        self.assertEqual(local_project_status(status('11', 'new'), MAPPING), 'waiting')
        self.assertEqual(local_project_status(status('10', 'new'), MAPPING), 'planned')
        self.assertEqual(local_project_status(status('77', 'indeterminate'), {}), 'active')


class StatusSyncTests(unittest.TestCase):
    def setUp(self):
        tjm.JiraManagementTests.setUp(self)
        save_preferences(SITE, {**preferences(SITE), 'mappings': {'ION': MAPPING}})
        self.remote.project_statuses.return_value = [{'id': str(i), 'name': str(i)} for i in range(10, 15)]
        self.issues = {}
        self.jira_issue('ION-123', '10', 'new', 'Tarefa remota')  # the hand-made link from the base setUp
        self.remote.issue.side_effect = lambda key: self.issues[key]
        self.remote.transitions.side_effect = lambda key: [{'id': f't{to}', 'to': status(to), 'fields': {}} for to in ('10', '11', '12', '13', '14')]
        self.remote.transition.side_effect = lambda key, transition: self.issues[key]['fields'].__setitem__('status', status(transition[1:]))

    def tearDown(self):
        tjm.JiraManagementTests.tearDown(self)

    def jira_issue(self, key, status_id, category, title='Item'):
        self.issues[key] = {'key': key, 'fields': {'summary': title, 'project': {'key': 'ION'}, 'status': status(status_id, category),
                                                    'issuetype': {'name': 'Epic', 'hierarchyLevel': 1}}}

    def epic_project(self):
        with Session(db.engine) as s:
            project = Project(name='Nordestão|ION Vendas', status='planned'); s.add(project); s.flush()
            s.add(JiraProjectLink(site=SITE, project_key='ION', project_id=project.id, epic_key='ION-1')); s.commit()
            return project.id

    def test_epic_status_comes_in_through_the_epic_mapping(self):
        project_id = self.epic_project()
        self.jira_issue('ION-1', '11', 'new')  # Aguardando Requisitos
        refresh_linked()
        with Session(db.engine) as s: self.assertEqual(s.get(Project, project_id).status, 'waiting')

    def test_project_status_goes_to_the_epic_automatically(self):
        project_id = self.epic_project()
        self.jira_issue('ION-1', '10', 'new')
        refresh_linked()
        from app import sync_jobs
        main.update_project(project_id, ProjectInput(name='Nordestão|ION Vendas', status='active'))
        import time
        jobs = [job for job in sync_jobs.list_jobs() if job['operation'] == 'project_status']
        self.assertEqual(len(jobs), 1)
        for _ in range(100):  # the queue runs in a worker thread
            if sync_jobs.get(jobs[0]['id'])['state'] not in ('queued', 'running'): break
            time.sleep(0.05)
        self.assertEqual(sync_jobs.get(jobs[0]['id'])['state'], 'success')
        self.assertEqual(self.issues['ION-1']['fields']['status']['id'], '13')
        # Sent status is the new agreement: no conflict and no change on the next refresh.
        result = refresh_linked()
        self.assertEqual(result['conflicts'], [])
        with Session(db.engine) as s: self.assertEqual(s.get(Project, project_id).status, 'active')

    def test_project_without_choice_waits_for_the_person(self):
        project_id = self.epic_project()
        self.jira_issue('ION-1', '10', 'new')
        save_preferences(SITE, {**preferences(SITE), 'mappings': {'ION': {'incoming': {'11': 'waiting', '12': 'waiting'}}}})
        # Already compatible (Pronto para Implantação = Planejado): nothing to send.
        self.assertFalse(sync_project_status(project_id))
        with Session(db.engine) as s: s.get(Project, project_id).status = 'waiting'; s.commit()
        # No epic status is named as waiting, so the in-progress ones are offered: the person picks one.
        self.assertFalse(sync_project_status(project_id))
        self.assertEqual(self.issues['ION-1']['fields']['status']['id'], '10')
        # Picking it on the project sends it and remembers it for next time.
        self.assertEqual(choose_project_status(project_id, '12')['jira_status']['id'], '12')
        self.assertEqual(self.issues['ION-1']['fields']['status']['id'], '12')
        self.assertEqual(preferences(SITE)['mappings']['ION']['epic']['waiting'], '12')
        with self.assertRaises(HTTPException):
            choose_project_status(project_id, '14')  # Done is not "Em aguardo"
        self.assertEqual(next(p for p in main.board()['projects'] if p['id'] == project_id)['jira']['jira_status']['id'], '12')

    def test_keep_local_project_status_resends_it(self):
        project_id = self.epic_project()
        self.jira_issue('ION-1', '10', 'new'); refresh_linked()
        with Session(db.engine) as s: s.get(Project, project_id).status = 'done'; s.commit()  # changed here, not sent
        self.jira_issue('ION-1', '12', 'indeterminate')  # and Paralisado in Jira
        self.assertEqual([c['field'] for c in refresh_linked()['conflicts']], ['project_status'])
        resolve_project(project_id, 'local')
        with Session(db.engine) as s: self.assertEqual(s.get(Project, project_id).status, 'done')
        self.assertEqual(self.issues['ION-1']['fields']['status']['id'], '14')

    def test_hand_linked_task_follows_only_the_jira_status(self):
        # setUp links "Tarefa" to ION-123 by hand.
        task_id = self.task['id']
        self.jira_issue('ION-123', '10', 'new', 'Título no Jira')
        refresh_linked()  # first look: remembers the agreement point
        self.jira_issue('ION-123', '12', 'indeterminate', 'Título no Jira')
        refresh_linked()
        with Session(db.engine) as s:
            task = s.get(Task, task_id)
            self.assertEqual((task.status, task.title), ('waiting', 'Tarefa'))
        # Both sides change: conflict; keep the local one.
        with Session(db.engine) as s: s.get(Task, task_id).status = 'done'; s.commit()
        self.jira_issue('ION-123', '13', 'indeterminate', 'Título no Jira')
        conflicts = refresh_linked()['conflicts']
        self.assertEqual([(c['task_id'], c['field'], c['local'], c['remote']) for c in conflicts], [(task_id, 'status', 'done', 'doing')])
        keep_local('ION-123', ['status'])
        self.assertEqual(refresh_linked()['conflicts'], [])
        # Use Jira for the status of a hand-made link.
        self.jira_issue('ION-123', '12', 'indeterminate', 'Título no Jira')
        refresh_linked(['ION-123'], ['status'], True)
        with Session(db.engine) as s: self.assertEqual(s.get(Task, task_id).status, 'waiting')

    def test_sent_task_status_becomes_the_reference(self):
        task_id = self.task['id']
        self.jira_issue('ION-123', '10', 'new'); refresh_linked()
        with Session(db.engine) as s: s.get(Task, task_id).status = 'doing'; s.commit()
        self.assertTrue(sync_status(task_id))
        self.assertEqual(self.issues['ION-123']['fields']['status']['id'], '13')
        with Session(db.engine) as s: self.assertEqual(json.loads(s.get(JiraLink, task_id).snapshot)['status'], 'doing')
        self.assertEqual(refresh_linked()['conflicts'], [])

    def test_preferences_keep_the_learned_choices(self):
        with self.assertRaises(HTTPException):
            management.put_preferences(management.PreferencesInput(mappings={'ION': {**MAPPING, 'incoming': {'999': 'waiting'}}}))
        # The screen saves other preferences without sending the mappings: the learned ones stay.
        saved = management.put_preferences(management.PreferencesInput(auto_sync_hours=True, status_on_move=False))
        self.assertEqual(saved['mappings']['ION']['epic_incoming'], {'11': 'waiting', '12': 'waiting'})
        self.assertFalse(saved['status_on_move'])
        task_id = self.task['id']
        with Session(db.engine) as s: s.get(Task, task_id).status = 'doing'; s.commit()
        self.assertFalse(sync_status(task_id, True))  # sending on move is off
        self.assertEqual(self.issues['ION-123']['fields']['status']['id'], '10')

    def test_task_options_follow_the_column(self):
        task_id = self.task['id']
        save_preferences(SITE, {**preferences(SITE), 'mappings': {}})
        self.issues['ION-123']['fields']['status'] = named('10')
        self.remote.transitions.side_effect = lambda key: [{'id': f't{to}', 'to': named(to), 'fields': {}} for to in NAMES]
        ids = lambda column: [item['id'] for item in task_status_options(task_id, column)['options']]
        self.assertEqual(ids('todo'), ['10', '11'])
        self.assertEqual(ids('doing'), ['13'])          # in progress, except the "waiting" names
        self.assertEqual(ids('waiting'), ['12'])        # Paralisado
        self.assertEqual(ids('done'), ['14'])
        self.assertEqual(next(t for t in main.board()['tasks'] if t['id'] == task_id)['jira']['jira_status']['name'], 'Pronto para Implantação')
        # Moving the card to Fazendo: only one compatible status, sent and remembered.
        with Session(db.engine) as s: s.get(Task, task_id).status = 'doing'; s.commit()
        self.assertTrue(sync_status(task_id))
        self.assertEqual(self.issues['ION-123']['fields']['status']['id'], '13')
        self.assertEqual(preferences(SITE)['mappings']['ION']['doing'], '13')
        # Back to A fazer: two options and nothing remembered yet, so the card asks.
        with Session(db.engine) as s: s.get(Task, task_id).status = 'todo'; s.commit()
        self.assertFalse(sync_status(task_id))
        self.assertEqual(next(t for t in main.board()['tasks'] if t['id'] == task_id)['jira']['jira_status']['column'], 'doing')
        choose_task_status(task_id, '11')
        self.assertEqual(self.issues['ION-123']['fields']['status']['id'], '11')
        self.assertEqual(next(t for t in main.board()['tasks'] if t['id'] == task_id)['jira']['jira_status'], {'id': '11', 'name': 'Aguardando Requisitos', 'category': 'new', 'column': 'todo'})
        # The chosen status is the reference: no change and no conflict on the next refresh.
        self.assertEqual(refresh_linked()['conflicts'], [])
        with Session(db.engine) as s: self.assertEqual(s.get(Task, task_id).status, 'todo')
        # Next time it goes to A fazer, the remembered status is used.
        with Session(db.engine) as s: s.get(Task, task_id).status = 'doing'; s.commit()
        sync_status(task_id)
        with Session(db.engine) as s: s.get(Task, task_id).status = 'todo'; s.commit()
        self.assertTrue(sync_status(task_id))
        self.assertEqual(self.issues['ION-123']['fields']['status']['id'], '11')
        with self.assertRaises(HTTPException):
            choose_task_status(task_id, '14')  # Done does not belong to A fazer


if __name__ == '__main__':
    unittest.main()
