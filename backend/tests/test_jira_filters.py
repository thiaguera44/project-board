import unittest
from unittest.mock import patch
from app.jira import JiraClient,JiraError,build_jql
import test_jira_management as tjm


class JqlFilterTests(unittest.TestCase):
    def test_filters_are_applied_by_jira(self):
        jql=build_jql('ION',assignee='me',epics=['ion-10','ION-11'],types=['10001'],updated_days=30,include_completed=False)
        self.assertEqual(jql,'project = "ION" AND (parent in ("ION-10", "ION-11") OR key in ("ION-10", "ION-11")) AND assignee = currentUser() AND issuetype in (10001) AND updated >= -30d AND statusCategory != Done ORDER BY updated DESC')
        self.assertIn('assignee is EMPTY',build_jql('ION',assignee='none'))
        self.assertIn('assignee = "5b10:abc-123"',build_jql('ION',assignee='5b10:abc-123'))
        self.assertEqual(build_jql('ION'),'project = "ION" ORDER BY updated DESC')

    def test_rejects_unsafe_values(self):
        for kwargs in ({'assignee':'x" OR project != "ION'},{'epics':['OUTRO-1']},{'epics':['ION-1) OR (1=1']},{'types':['1 OR 2']},{'updated_days':9999}):
            with self.assertRaises(JiraError):build_jql('ION',**kwargs)

    def test_epics_lists_only_epic_types_with_responsible(self):
        remote=JiraClient('https://ionsistemas.atlassian.net','ana@example.com','token')
        answers={'/project/ION':{'issueTypes':[{'id':'10000','name':'Epic','hierarchyLevel':1},{'id':'10001','name':'Tarefa','hierarchyLevel':0}]}}
        def request(path,method='GET',body=None):
            if path in answers:return answers[path]
            self.assertIn('issuetype in (10000)',body['jql']);self.assertIn('assignee = currentUser()',body['jql']);self.assertIn('statusCategory != Done',body['jql'])
            return {'issues':[{'key':'ION-10','fields':{'summary':'Cliente A','status':{'name':'Em andamento','statusCategory':{'key':'indeterminate'}},'assignee':{'displayName':'Ana'}}}]}
        with patch.object(remote,'request',side_effect=request):
            self.assertEqual(remote.epics('ION','me'),[{'key':'ION-10','summary':'Cliente A','status':'Em andamento','done':False,'assignee':'Ana'}])

    def test_assignable_users_and_project_leads(self):
        remote=JiraClient('https://ionsistemas.atlassian.net','ana@example.com','token')
        with patch.object(remote,'request',return_value=[{'accountId':'a1','displayName':'Ana Souza','active':True},{'accountId':'a2','displayName':'Inativo','active':False}]) as request:
            self.assertEqual(remote.assignable_users('ION','ana'),[{'account_id':'a1','name':'Ana Souza'}])
            self.assertIn('project=ION',request.call_args.args[0]);self.assertIn('query=ana',request.call_args.args[0])
        with patch.object(remote,'request',return_value={'values':[{'key':'ION','name':'Implantação','lead':{'displayName':'Ana'}}],'isLast':True}) as request:
            self.assertEqual(remote.projects(True)[0]['lead']['displayName'],'Ana');self.assertIn('expand=lead',request.call_args.args[0])

class PreviewFilterTests(unittest.TestCase):
    setUp=tjm.JiraManagementTests.setUp
    tearDown=tjm.JiraManagementTests.tearDown
    issue=tjm.JiraManagementTests.issue
    prepare=tjm.JiraManagementTests.prepare
    def test_preview_with_chosen_epics_and_filters_uses_one_filtered_search(self):
        self.prepare()
        from app.routers import jira_management as management
        management.preview('ION',epic_keys='ION-10,ion-11',assignee='me',types='10001',updated_days=30,incremental=False)
        kwargs=self.remote.search.call_args.kwargs
        self.assertEqual(kwargs['epics'],['ION-10','ION-11']);self.assertEqual(kwargs['assignee'],'me');self.assertEqual(kwargs['types'],['10001']);self.assertEqual(kwargs['updated_days'],30);self.assertIsNone(kwargs['limit'])
        self.remote.epic_issues.assert_not_called()

    def test_epic_list_marks_epics_already_imported(self):
        from app.routers import jira_management as management
        from app.models import JiraProjectLink,Project
        from app import database as db
        from sqlalchemy.orm import Session
        with Session(db.engine) as s:
            project=Project(name='Cliente A');s.add(project);s.flush();s.add(JiraProjectLink(site=self.remote.site,project_key='ION',project_id=project.id,epic_key='ION-10'));s.commit()
        self.remote.epics.return_value=[{'key':'ION-10','summary':'Cliente A','status':'','done':False,'assignee':'Ana'},{'key':'ION-11','summary':'Cliente B','status':'','done':False,'assignee':'Ana'}]
        rows=management.epics('ion',assignee='me')
        self.assertEqual([row['imported'] for row in rows],[True,False]);self.remote.epics.assert_called_once_with('ION','me','',False)

if __name__=='__main__':unittest.main()
