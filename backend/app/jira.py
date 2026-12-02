"""Jira Cloud client for a personal desktop connection."""
import base64
import json
import re
from copy import deepcopy
from threading import RLock
from time import monotonic
from urllib.parse import urlsplit, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from app.credentials import CredentialStore

ISSUE_FIELDS = ['summary','status','project','duedate','timeoriginalestimate','assignee','priority','updated','issuetype','parent']

class JiraError(Exception):
    def __init__(self,message,rejected=False):
        super().__init__(message);self.rejected=rejected

def normalize_site(value):
    parsed=urlsplit(value.strip())
    if parsed.scheme!='https' or not re.fullmatch(r'[a-z0-9-]+\.atlassian\.net',parsed.hostname or '') or parsed.username or parsed.password or parsed.port:
        raise ValueError('Informe o endereço HTTPS do seu Jira Cloud (empresa.atlassian.net).')
    return f'https://{parsed.hostname}'

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

PROJECT_KEY=re.compile(r'[A-Z][A-Z0-9_]*')
ISSUE_KEY=re.compile(r'[A-Z][A-Z0-9_]*-\d+')
ACCOUNT_ID=re.compile(r'[A-Za-z0-9:_\-]{1,128}')

def build_jql(project,query='',include_completed=True,assignee='',epics=(),types=(),updated_days=0):
    """JQL with every filter applied by Jira itself, so only the needed issues are downloaded."""
    if not PROJECT_KEY.fullmatch(project):raise JiraError('Chave de projeto inválida.',True)
    parts=[f'project = "{project}"']
    epics=[str(key).strip().upper() for key in epics if str(key).strip()]
    if any(not ISSUE_KEY.fullmatch(key) or key.rsplit('-',1)[0]!=project for key in epics):raise JiraError('Os épicos precisam ser deste projeto Jira.',True)
    if epics:
        keys=', '.join(f'"{key}"' for key in epics)
        parts.append(f'(parent in ({keys}) OR key in ({keys}))')
    if query.strip():
        value=query.strip().upper()
        parts.append(f'key = "{value}"' if ISSUE_KEY.fullmatch(value) else 'text ~ '+json.dumps(query.strip(),ensure_ascii=False))
    if assignee:
        if assignee=='me':parts.append('assignee = currentUser()')
        elif assignee=='none':parts.append('assignee is EMPTY')
        elif ACCOUNT_ID.fullmatch(assignee):parts.append(f'assignee = "{assignee}"')
        else:raise JiraError('Responsável inválido.',True)
    types=[str(item) for item in types if str(item)]
    if types:
        if any(not item.isdigit() for item in types):raise JiraError('Tipo de item inválido.',True)
        parts.append(f'issuetype in ({", ".join(types)})')
    if updated_days:
        if not 1<=int(updated_days)<=3650:raise JiraError('Período inválido.',True)
        parts.append(f'updated >= -{int(updated_days)}d')
    if not include_completed:parts.append('statusCategory != Done')
    return ' AND '.join(parts)+' ORDER BY updated DESC'

class JiraClient:
    _cache={}
    _cache_lock=RLock()
    def __init__(self,site,email,token,opener=None):
        self.site=normalize_site(site)
        self.opener=opener or build_opener(NoRedirect()).open
        self.headers={'Authorization':'Basic '+base64.b64encode(f'{email}:{token}'.encode()).decode(),'Content-Type':'application/json','Accept':'application/json'}
        import hashlib
        self.scope=hashlib.sha256(f'{self.site}:{email}:{token}'.encode()).hexdigest()
    def request(self,path,method='GET',body=None):
        request=Request(self.site+'/rest/api/3'+path,headers=self.headers,method=method,data=json.dumps(body).encode() if body is not None else None)
        try:
            with self.opener(request,timeout=30) as response:
                payload=response.read()
                return json.loads(payload.decode()) if payload else {}
        except HTTPError as exc:
            message={400:'O Jira recusou os dados. Confira a tarefa e as permissões de registro de tempo.',401:'E-mail ou token recusado pelo Jira.',403:'Seu usuário não tem permissão para esta ação no Jira.',404:'Tarefa não encontrada ou sem acesso no Jira.',429:'Limite de consultas do Jira atingido. Tente mais tarde.'}.get(exc.code,f'Falha no Jira ({exc.code}).')
            raise JiraError(message,400<=exc.code<500) from exc
        except (URLError,TimeoutError,OSError,ValueError) as exc:
            raise JiraError('Não foi possível confirmar a resposta do Jira.') from exc
    def test(self): return self.request('/myself')
    def issue(self,key):
        if not re.fullmatch(r'[A-Z][A-Z0-9_]*-\d+',key): raise JiraError('Informe uma chave válida, como ION-123.',True)
        return self.request(f'/issue/{key}?fields={",".join(ISSUE_FIELDS)}')
    def issues(self,keys):
        """Fetch issues in Jira search batches while preserving the requested order."""
        ordered=list(dict.fromkeys(str(key).upper() for key in keys))
        if not ordered or any(not re.fullmatch(r'[A-Z][A-Z0-9_]*-\d+',key) for key in ordered):
            raise JiraError('Uma das chaves Jira é inválida.',True)
        found={}
        for start in range(0,len(ordered),100):
            chunk=ordered[start:start+100]
            quoted=','.join(json.dumps(key) for key in chunk)
            page=self.request('/search/jql','POST',{'jql':f'key in ({quoted})','maxResults':len(chunk),'fields':ISSUE_FIELDS})
            rows=page.get('issues')
            if not isinstance(rows,list):raise JiraError('A lista de tarefas do Jira é inválida.')
            found.update((row['key'],row) for row in rows)
        missing=[key for key in ordered if key not in found]
        if missing:raise JiraError(f'Não foi possível consultar {len(missing)} item(ns) selecionado(s) no Jira.')
        return [found[key] for key in ordered]
    def epic_issues(self,epic_key):
        epic_key=str(epic_key).upper()
        if not re.fullmatch(r'[A-Z][A-Z0-9_]*-\d+',epic_key):raise JiraError('Informe uma chave de épico válida.',True)
        def fetch():
            epic=self.issue(epic_key);rows=[];token=None;seen=set()
            for _ in range(100):
                body={'jql':f'parent = {json.dumps(epic_key)} ORDER BY updated DESC','maxResults':100,'fields':ISSUE_FIELDS}
                if token:body['nextPageToken']=token
                page=self.request('/search/jql','POST',body);batch=page.get('issues')
                if not isinstance(batch,list):raise JiraError('A lista de tarefas filhas do épico é inválida.')
                rows.extend(batch);token=page.get('nextPageToken')
                if page.get('isLast') or not token:return [epic,*rows]
                if token in seen:raise JiraError('O Jira repetiu a paginação das tarefas filhas.')
                seen.add(token)
            raise JiraError('O épico possui tarefas demais para uma consulta completa.')
        return self.cached(('epic',epic_key),fetch)
    def cached(self,key,fetch,refresh=False):
        with self._cache_lock:
            cached=self._cache.get((self.scope,key))
            if not refresh and cached and cached[0]>monotonic():return deepcopy(cached[1])
        result=fetch()
        with self._cache_lock:
            if len(self._cache)>128:self._cache.clear()
            self._cache[(self.scope,key)]=(monotonic()+120,deepcopy(result))
        return result
    def projects(self,refresh=False):
        def fetch():
            rows=[];start=0
            for _ in range(100):
                page=self.request('/project/search?'+urlencode({'startAt':start,'maxResults':50,'expand':'lead'}))
                values=page.get('values',[]);rows.extend(values);start+=len(values)
                if page.get('isLast') or not values or start>=page.get('total',start+1):return rows
            raise JiraError('A lista de projetos é grande demais. Não foi usada uma lista incompleta.')
        return self.cached('projects',fetch,refresh)
    def project_statuses(self,key):
        if not re.fullmatch(r'[A-Z][A-Z0-9_]*',key):raise JiraError('Chave de projeto inválida.',True)
        def fetch():
            result={}
            for kind in self.request(f'/project/{key}/statuses'):
                for status in kind.get('statuses',[]):result[str(status['id'])]=status
            return list(result.values())
        return self.cached(('statuses',key),fetch)
    def search(self,project,query='',limit=None,include_completed=True,assignee='',epics=(),types=(),updated_days=0):
        jql=build_jql(project,query=query,include_completed=include_completed,assignee=assignee,epics=epics,types=types,updated_days=updated_days)
        def fetch():
            rows=[];token=None;seen=set()
            for _ in range(100):
                body={'jql':jql,'maxResults':min(100,limit or 100),'fields':ISSUE_FIELDS}
                if token:body['nextPageToken']=token
                page=self.request('/search/jql','POST',body)
                batch=page.get('issues')
                if not isinstance(batch,list):raise JiraError('A lista de tarefas do Jira é inválida.')
                rows.extend(batch)
                if limit and len(rows)>=limit:return rows[:limit]
                token=page.get('nextPageToken')
                if page.get('isLast') or not token:return rows
                if token in seen:raise JiraError('O Jira repetiu a paginação. A lista incompleta foi descartada.')
                seen.add(token)
            raise JiraError('A consulta ultrapassou 10.000 tarefas. Consulte um projeto menor.')
        return fetch() if query.strip() or limit else self.cached(('search',jql),fetch)
    def issue_types(self,key):
        """Issue types used by a project, with hierarchy level (1 = epic, -1 = subtask)."""
        if not PROJECT_KEY.fullmatch(key):raise JiraError('Chave de projeto inválida.',True)
        def fetch():
            rows=self.request(f'/project/{key}').get('issueTypes',[])
            return [{'id':str(row.get('id','')),'name':row.get('name',''),'hierarchy_level':row.get('hierarchyLevel',0),'subtask':bool(row.get('subtask'))} for row in rows if row.get('id')]
        return self.cached(('types',key),fetch)
    def assignable_users(self,key,query=''):
        """People who can be assigned in the project, searched by name or e-mail."""
        if not PROJECT_KEY.fullmatch(key):raise JiraError('Chave de projeto inválida.',True)
        def fetch():
            rows=self.request('/user/assignable/search?'+urlencode({'project':key,'query':query.strip(),'maxResults':20}))
            return [{'account_id':row['accountId'],'name':row.get('displayName') or row['accountId']} for row in rows if isinstance(row,dict) and row.get('accountId') and row.get('active',True)]
        return self.cached(('users',key,query.strip().casefold()),fetch)
    def epics(self,key,assignee='',query='',include_completed=False,limit=200):
        """Only the project's epics (light list), optionally by responsible person and text."""
        epic_types=[row['id'] for row in self.issue_types(key) if row['hierarchy_level']==1 or row['name'].casefold() in ('epic','épico')]
        if not epic_types:return []
        jql=build_jql(key,query=query,include_completed=include_completed,assignee=assignee,types=epic_types)
        page=self.request('/search/jql','POST',{'jql':jql,'maxResults':min(100,limit),'fields':['summary','status','assignee','updated']})
        rows=[]
        for issue in page.get('issues',[]):
            fields=issue.get('fields') or {};status=fields.get('status') or {}
            rows.append({'key':issue['key'],'summary':fields.get('summary') or issue['key'],'status':status.get('name',''),'done':(status.get('statusCategory') or {}).get('key')=='done','assignee':(fields.get('assignee') or {}).get('displayName','')})
        return rows

    def transitions(self,key):return self.request(f'/issue/{key}/transitions?expand=transitions.fields').get('transitions',[])
    def transition(self,key,transition_id):return self.request(f'/issue/{key}/transitions','POST',{'transition':{'id':str(transition_id)}})
    def worklogs(self,key):
        if not re.fullmatch(r'[A-Z][A-Z0-9_]*-\d+',key):raise JiraError('Chave Jira inválida.',True)
        rows=[];start=0
        for _ in range(100):
            page=self.request(f'/issue/{key}/worklog?'+urlencode({'startAt':start,'maxResults':100,'expand':'properties'}))
            batch=page.get('worklogs')
            if not isinstance(batch,list) or not isinstance(page.get('total'),int):raise JiraError('A consulta de horas está incompleta.')
            if page.get('startAt',start)!=start:raise JiraError('O Jira repetiu a paginação dos registros de horas.')
            rows.extend(batch);start+=len(batch)
            if start>=page['total']:return rows
            if not batch:raise JiraError('Não foi possível consultar todas as horas da tarefa.')
        raise JiraError('A tarefa tem registros demais para conferência automática.')
    def worklog(self,key,worklog_id):
        if not re.fullmatch(r'[A-Z][A-Z0-9_]*-\d+',key) or not str(worklog_id).isdigit():raise JiraError('Informe um identificador numérico de worklog.',True)
        return self.request(f'/issue/{key}/worklog/{worklog_id}?expand=properties')
    def add_worklog(self,key,seconds,started,note,reference=''):
        body={'timeSpentSeconds':seconds,'started':started,'comment':{'type':'doc','version':1,'content':[{'type':'paragraph','content':[{'type':'text','text':note}]}]}}
        if reference:body['properties']=[{'key':'project-board-reference','value':{'reference':reference}}]
        return self.request(f'/issue/{key}/worklog?adjustEstimate=leave','POST',body)

class JiraCredentialStore(CredentialStore):
    def save_connection(self,site,email,token):
        self.save(json.dumps({'site':normalize_site(site),'email':email.strip()}),token)
    def connection(self):
        credentials=self.load()
        if not credentials:return None
        return {**json.loads(credentials['app_key']),'token':credentials['user_token']}
