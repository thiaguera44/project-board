import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from app.runrunit import RunrunClient, RunrunError


class RunrunClientTests(unittest.TestCase):
    def setUp(self):
        RunrunClient._cache.clear()
        self.client=RunrunClient('test-app','test-user')

    def test_board_cache_is_shared_isolated_and_refreshable(self):
        rows=[{'id':1,'board_id':7,'board_name':'Board'}]
        with patch.object(RunrunClient,'_task_pages',return_value=rows) as fetch:
            self.assertEqual(self.client.boards(),[{'id':7,'name':'Board'}])
            second=RunrunClient('test-app','test-user')
            result=second.boards();result[0]['name']='Changed'
            self.assertEqual(self.client.boards()[0]['name'],'Board')
            self.assertEqual(fetch.call_count,1)
            self.client.boards(refresh=True)
            RunrunClient('test-app','other-user').boards()
            self.assertEqual(fetch.call_count,3)

    def test_cache_expires_and_does_not_cache_errors(self):
        with patch('app.runrunit.monotonic',return_value=0), patch.object(self.client,'_request',return_value=[]):
            self.client.users()
        with patch('app.runrunit.monotonic',return_value=121), patch.object(self.client,'_request',side_effect=RunrunError('Offline')) as fetch:
            for _ in range(2):
                with self.assertRaises(RunrunError): self.client.users()
            self.assertEqual(fetch.call_count,2)

    def test_task_pages_are_fresh_and_keep_board_filter(self):
        with patch.object(self.client,'_request',side_effect=[[{'id':n} for n in range(100)],[{'id':101}],[]]) as fetch:
            self.assertEqual(len(self.client.tasks(7)),101)
            self.assertEqual(fetch.call_args_list[1].kwargs['query'],{'board_id':7,'page':2,'limit':100})
            self.assertEqual(self.client.tasks(7),[])

    def test_invalid_or_incomplete_task_lists_fail(self):
        for payload in ({'error':'unexpected'},'text',[None]):
            with patch.object(self.client,'_request',return_value=payload), self.assertRaises(RunrunError):
                self.client.tasks(7)
        with patch.object(self.client,'_request',return_value=[{'id':n} for n in range(100)]), self.assertRaises(RunrunError):
            self.client.tasks(7)

    def test_hour_submission_is_never_retried_automatically(self):
        with patch.object(self.client,'opener',side_effect=HTTPError('https://example.invalid',429,'Limit',{},None)) as opener:
            with self.assertRaises(RunrunError): self.client.add_manual_work(1,60,'2026-10-06')
            self.assertEqual(opener.call_count,1)
