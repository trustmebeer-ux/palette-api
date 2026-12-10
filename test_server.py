import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from server import Store, create_server


class APITest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'palettes.json'
        self.server = create_server('127.0.0.1', 0, self.path)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.tmp.cleanup()

    def call(self, method, path, data=None, headers=None):
        body = json.dumps(data).encode() if data is not None else None
        req = Request(self.url + path, data=body, method=method,
                      headers={'Content-Type': 'application/json', **(headers or {})})
        try:
            response = urlopen(req, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            raw = response.read()
            return response.status, json.loads(raw) if raw else None, response.headers

    def test_health(self):
        self.assertEqual(self.call('GET', '/health')[:2], (200, {'status': 'ok'}))

    def test_create_list_delete_and_persist(self):
        self.assertEqual(self.call('GET', '/palettes')[:2], (200, []))
        status, item, _ = self.call('POST', '/palettes', {'name': ' Sky ', 'colors': ['#abcdef', '#ffffff']})
        self.assertEqual(status, 201)
        self.assertEqual(item['name'], 'Sky')
        self.assertEqual(item['colors'], ['#ABCDEF', '#FFFFFF'])
        self.assertEqual(self.call('GET', '/palettes')[1], [item])
        self.assertEqual(Store(self.path).list(), [item])
        self.assertEqual(self.call('DELETE', '/palettes/' + item['id'])[0], 204)
        self.assertEqual(Store(self.path).list(), [])
        self.assertEqual(self.call('DELETE', '/palettes/' + item['id'])[0], 404)

    def test_invalid_inputs(self):
        for data in [[], {'name': '', 'colors': ['#123456', '#FFFFFF']},
                     {'name': 'A', 'colors': ['#123456']},
                     {'name': 'A', 'colors': ['bad', '#FFFFFF']},
                     {'name': 'A', 'colors': ['#123456'] * 9}]:
            with self.subTest(data=data):
                self.assertEqual(self.call('POST', '/palettes', data)[0], 400)
        self.assertEqual(self.call('GET', '/palettes')[1], [])

    def test_unknown_route(self):
        self.assertEqual(self.call('GET', '/unknown')[0], 404)

    def test_cors_preflight(self):
        status, _, headers = self.call('OPTIONS', '/palettes', headers={
            'Origin': 'https://example.github.io', 'Access-Control-Request-Private-Network': 'true'})
        self.assertEqual(status, 204)
        self.assertEqual(headers['Access-Control-Allow-Origin'], '*')
        self.assertEqual(headers['Access-Control-Allow-Private-Network'], 'true')


if __name__ == '__main__':
    unittest.main()
