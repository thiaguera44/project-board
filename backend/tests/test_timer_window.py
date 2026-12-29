import asyncio
import json
import os
from pathlib import Path
import sys
from threading import Barrier, Thread
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import desktop
from app import main
from app.routers import desktop_window

URL = '/api/desktop/timer-window'


def request(method, origin=None):
    """Runs the real app, middleware included, and returns (status, body)."""
    headers = [(b'host', b'127.0.0.1:5000')] + ([(b'origin', origin.encode())] if origin else [])
    scope = {'type': 'http', 'asgi': {'version': '3.0'}, 'http_version': '1.1', 'method': method, 'scheme': 'http',
             'path': URL, 'raw_path': URL.encode(), 'query_string': b'', 'root_path': '', 'headers': headers,
             'client': ('127.0.0.1', 1), 'server': ('127.0.0.1', 5000)}
    sent = []

    async def run():
        finished = asyncio.Event()
        first = True

        async def receive():
            nonlocal first
            if first:
                first = False
                return {'type': 'http.request', 'body': b'', 'more_body': False}
            await finished.wait()
            return {'type': 'http.disconnect'}

        async def send(message):
            sent.append(message)

        await main.app(scope, receive, send)
        finished.set()

    asyncio.run(run())
    return sent[0]['status'], json.loads(b''.join(item.get('body', b'') for item in sent[1:]))


class FakeEvent:
    def __init__(self):
        self.handlers = []

    def __iadd__(self, handler):
        self.handlers.append(handler)
        return self


class FakeBar:
    def __init__(self, options):
        self.options = options
        self.calls = []
        self.events = type('Events', (), {name: FakeEvent() for name in ('shown', 'moved', 'closed')})()

    def show(self): self.calls.append('show')
    def restore(self): self.calls.append('restore')
    def destroy(self): self.calls.append('destroy')

    def closed(self):
        for handler in self.events.closed.handlers:
            handler()


class TimerWindowTest(unittest.TestCase):
    def setUp(self):
        self.bars = []

        def create_window(*args, **options):
            time.sleep(0.02)
            self.bars.append(FakeBar(options))
            return self.bars[-1]

        for item in (patch.object(desktop.webview, 'create_window', create_window),
                     patch.object(desktop.webview, 'screens', []),
                     patch.dict(os.environ, {'PROJECT_BOARD_DESKTOP': '1'})):
            item.start()
            self.addCleanup(item.stop)
        self.api = desktop.DesktopApi('http://127.0.0.1:5000', Path(__file__).with_name('.missing-folder'))
        self.addCleanup(desktop_window.register_timer_bar, None)

    def test_is_not_found_outside_the_desktop_app(self):
        for method in ('GET', 'POST', 'DELETE'):
            status, body = request(method)
            self.assertEqual(status, 404)
            self.assertIn('aplicativo desktop', body['detail'])

    def test_opens_one_bar_brings_it_back_and_closes_it(self):
        desktop_window.register_timer_bar(self.api)
        self.assertEqual(request('GET'), (200, {'open': False}))
        self.assertEqual(request('POST'), (200, {'ok': True}))
        self.assertEqual(request('GET'), (200, {'open': True}))
        # The page button and the route share the same bar.
        self.assertTrue(self.api.show_timer('#102030'))
        self.assertEqual(request('POST'), (200, {'ok': True}))
        self.assertEqual(len(self.bars), 1)
        self.assertEqual(self.bars[0].calls, ['show', 'restore', 'show', 'restore'])
        self.assertEqual(request('DELETE'), (200, {'ok': True}))
        self.assertEqual(self.bars[0].calls[-1], 'destroy')
        self.assertEqual(request('GET'), (200, {'open': False}))
        # Closing again is harmless.
        self.assertEqual(request('DELETE'), (200, {'ok': True}))

    def test_reuses_the_last_theme_color(self):
        desktop_window.register_timer_bar(self.api)
        request('POST')
        self.assertEqual(self.bars[0].options['background_color'], '#ffffff')
        self.api.show_timer('#102030')
        self.api.show_timer('red')
        request('DELETE')
        request('POST')
        self.assertEqual(self.bars[1].options['background_color'], '#102030')

    def test_simultaneous_requests_never_open_a_second_bar(self):
        start = Barrier(4)

        def ask():
            start.wait()
            self.api.show_timer()

        threads = [Thread(target=ask) for _ in range(4)]
        for thread in threads: thread.start()
        for thread in threads: thread.join()
        self.assertEqual(len(self.bars), 1)

    def test_late_close_event_keeps_the_new_bar(self):
        self.api.show_timer()
        self.api.close_timer()
        self.api.show_timer()
        self.bars[0].closed()
        self.assertTrue(self.api.timer_is_open())
        self.bars[1].closed()
        self.assertFalse(self.api.timer_is_open())

    def test_other_origins_are_still_refused(self):
        desktop_window.register_timer_bar(self.api)
        for method in ('POST', 'DELETE'):
            status, body = request(method, 'https://exemplo.invalid')
            self.assertEqual((status, body['detail']), (403, 'Origem não permitida'))
        self.assertEqual(self.bars, [])
        self.assertEqual(request('POST', 'http://127.0.0.1:5000')[0], 200)

    def test_window_failure_becomes_a_clear_message(self):
        desktop_window.register_timer_bar(self.api)
        with patch.object(self.api, 'show_timer', side_effect=RuntimeError('gui')):
            status, body = request('POST')
        self.assertEqual((status, body['detail']), (503, 'Não foi possível abrir o cronômetro fixo.'))


if __name__ == '__main__':
    unittest.main()
