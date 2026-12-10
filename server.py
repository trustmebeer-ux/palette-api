import json
import os
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from uuid import uuid4


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.Lock()
        self.items = json.loads(self.path.read_text()) if self.path.exists() else []

    def list(self):
        with self.lock:
            return list(self.items)

    def save(self, items):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix('.tmp')
        temp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8')
        temp.replace(self.path)
        self.items = items

    def add(self, data):
        name, colors = validate(data)
        item = {'id': str(uuid4()), 'name': name, 'colors': colors}
        with self.lock:
            self.save([*self.items, item])
        return item

    def delete(self, item_id):
        with self.lock:
            remaining = [item for item in self.items if item['id'] != item_id]
            if len(remaining) == len(self.items):
                return False
            self.save(remaining)
            return True


def validate(data):
    if not isinstance(data, dict):
        raise ValueError('Expected a JSON object')
    name = data.get('name')
    colors = data.get('colors')
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 60:
        raise ValueError('Name must contain 1–60 characters')
    if not isinstance(colors, list) or not 2 <= len(colors) <= 8:
        raise ValueError('Choose 2–8 colors')
    if not all(isinstance(c, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', c) for c in colors):
        raise ValueError('Colors must have the #RRGGBB format')
    return name.strip(), [c.upper() for c in colors]


def create_server(host, port, path):
    store = Store(path)

    class Handler(BaseHTTPRequestHandler):
        def cors(self):
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            if self.headers.get('Access-Control-Request-Private-Network') == 'true':
                self.send_header('Access-Control-Allow-Private-Network', 'true')

        def reply(self, status, data=None):
            self.send_response(status)
            self.cors()
            if data is not None:
                body = json.dumps(data, ensure_ascii=False).encode('utf-8')
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.end_headers()

        def do_OPTIONS(self):
            self.reply(204)

        def do_GET(self):
            if self.path == '/health':
                self.reply(200, {'status': 'ok'})
            elif self.path == '/palettes':
                self.reply(200, store.list())
            else:
                self.reply(404, {'error': 'Not found'})

        def do_POST(self):
            if self.path != '/palettes':
                self.reply(404, {'error': 'Not found'})
                return
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size <= 16384:
                    raise ValueError('Invalid request size')
                data = json.loads(self.rfile.read(size))
                item = store.add(data)
            except (ValueError, UnicodeError) as error:
                self.reply(400, {'error': str(error)})
                return
            self.reply(201, item)

        def do_DELETE(self):
            if self.path.startswith('/palettes/') and store.delete(self.path.split('/')[-1]):
                self.reply(204)
            else:
                self.reply(404, {'error': 'Not found'})

    return ThreadingHTTPServer((host, port), Handler)


if __name__ == '__main__':
    server = create_server('0.0.0.0', int(os.getenv('PORT', '8765')),
                           os.getenv('DATA_FILE', 'data/palettes.json'))
    print(f'Palette API listening on port {server.server_port}', flush=True)
    server.serve_forever()
