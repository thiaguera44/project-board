import tempfile
import time
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch
from fastapi import HTTPException
from sqlalchemy import create_engine
from app import database as db,sync_jobs as jobs
from app.migrations import migrate

class BackgroundJobsTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.engine=create_engine('sqlite:///'+str(Path(self.folder.name)/'jobs.db'),connect_args={'check_same_thread':False})
        self.engine_patch=patch.object(db,'engine',self.engine);self.engine_patch.start();migrate(self.engine)
    def tearDown(self):
        deadline=time.monotonic()+5
        while jobs.active() and time.monotonic()<deadline:time.sleep(.01)
        self.assertFalse(jobs.active());self.engine_patch.stop();self.engine.dispose();self.folder.cleanup()
    def wait(self,identifier):
        deadline=time.monotonic()+5
        while time.monotonic()<deadline:
            result=jobs.get(identifier)
            if result['state'] not in ('queued','running'):return result
            time.sleep(.01)
        self.fail('A operação não terminou.')
    def test_background_progress_duplicate_guard_and_durable_result(self):
        entered=Event();release=Event()
        def dispatch(*args):
            jobs.progress(1,2,'Primeiro registro',{'entry_id':1,'state':'sent'});entered.set();release.wait(3)
            return {'sent':1,'errors':['Registro 2 sem permissão']}
        with patch.object(jobs,'dispatch',side_effect=dispatch):
            job=jobs.start('jira','hours',{'entry_id':1});self.assertTrue(entered.wait(2))
            try:
                current=jobs.get(job['id']);self.assertEqual((current['done'],current['total']),(1,2))
                self.assertNotIn('data',current)
                with self.assertRaises(HTTPException):jobs.start('jira','hours',{'entry_id':1})
                with self.engine.connect() as connection:self.assertEqual(connection.exec_driver_sql('SELECT 1').scalar(),1)
            finally:release.set()
            result=self.wait(job['id']);self.assertEqual(result['state'],'partial');self.assertEqual(result['result']['sent'],1)
        self.assertTrue(any(row['id']==job['id'] for row in jobs.list_jobs()))
    def test_failure_is_sanitized_and_interrupted_jobs_are_not_replayed(self):
        with patch.object(jobs,'dispatch',side_effect=RuntimeError('secret-token')):
            result=self.wait(jobs.start('runrun','hours',{})['id'])
            self.assertEqual(result['state'],'failed');self.assertNotIn('secret-token',result['error'])
        result.update(state='running',data={});jobs.persist(result)
        with patch.object(jobs,'dispatch') as remote:
            jobs.recover_interrupted();self.assertEqual(jobs.get(result['id'])['state'],'failed');remote.assert_not_called()
