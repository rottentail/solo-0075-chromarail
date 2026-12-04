import json
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse

from .errors import Missing, Rejected
from .format import MAX_SOURCE
from .records import canonical
from .swatch import LABELS

WEB = Path(__file__).parent / 'web'
ASSETS = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
          '.js': 'text/javascript; charset=utf-8'}


class Handler(BaseHTTPRequestHandler):
    def send(self, payload, mime, status=200, download=None):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-store')
        if download:
            self.send_header('Content-Disposition', f'attachment; filename="{download}"')
        self.end_headers()
        try:
            self.wfile.write(payload)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def json(self, data, status=200):
        self.send(canonical(data), 'application/json; charset=utf-8', status)

    def body(self, limit):
        try:
            size = int(self.headers.get('Content-Length', ''))
        except ValueError as exc:
            raise Rejected('缺少有效的请求长度') from exc
        if not 0 < size <= limit:
            raise Rejected('请求大小超出容量上限')
        self.connection.settimeout(30)
        data = self.rfile.read(size)
        if len(data) != size:
            raise Rejected('上传字节尚未读完')
        return data

    def read_json(self):
        if self.headers.get_content_type() != 'application/json':
            raise Rejected('需要 JSON 请求')
        try:
            data = json.loads(self.body(32768))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise Rejected('无法读取 JSON') from exc
        if not isinstance(data, dict):
            raise Rejected('需要 JSON 对象')
        return data

    def do_GET(self):
        self.run_route(False)

    def do_POST(self):
        self.run_route(True)

    def run_route(self, post):
        try:
            host = self.headers.get('Host', '').split(':')[0]
            origin = self.headers.get('Origin')
            if host not in ('127.0.0.1', 'localhost') or (origin and origin != f'http://{self.headers["Host"]}'):
                raise Rejected('此工位只接受本机同源访问')
            self.route(urlparse(self.path).path.split('/')[1:], post)
        except (Rejected, TimeoutError) as exc:
            self.json({'error': str(exc) or '读取请求超时'}, 400)
        except Missing as exc:
            self.json({'error': str(exc)}, 404)

    def route(self, path, post):
        bed = self.server.workstation
        if not post:
            if path == ['']:
                return self.send((WEB / 'index.html').read_bytes(), ASSETS['.html'])
            if len(path) == 2 and path[0] == 'assets':
                file = WEB / path[1]
                if file.suffix in ASSETS and file.is_file():
                    return self.send(file.read_bytes(), ASSETS[file.suffix])
            if path == ['api', 'library']:
                return self.json({'demos': LABELS, 'clips': bed.vault.list('clips', '.y4m'),
                                  'masters': bed.vault.list('masters', '.zip')})
            if len(path) == 3 and path[:2] == ['api', 'clips']:
                return self.json(bed.clip(path[2]).info())
            if len(path) == 3 and path[:2] == ['api', 'interpretations']:
                return self.json(bed.get_revision(path[2]))
            if len(path) == 3 and path[:2] == ['api', 'masters']:
                return self.send(bed.download(path[2]), 'application/zip', download=f'signal-{path[2][:12]}.zip')
        else:
            if path == ['api', 'clips']:
                return self.json(bed.ingest(self.body(MAX_SOURCE)), 201)
            if len(path) == 3 and path[:2] == ['api', 'demos']:
                return self.json(bed.demo(path[2]))
            if path == ['api', 'interpretations']:
                return self.json(bed.create_revision(self.read_json()), 201)
            if path == ['api', 'receipts']:
                return self.json(bed.verify(self.body(MAX_SOURCE + 1024 * 1024)))
            if len(path) == 4 and path[:2] == ['api', 'interpretations']:
                result = bed.execute(path[3], path[2], self.read_json())
                if path[3] == 'image':
                    return self.send(result, 'image/png')
                return self.json(result)
        raise Missing('没有这个页面或操作')
