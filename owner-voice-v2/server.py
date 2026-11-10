"""Rhodium Owner Voice V2: standard-library-only, localhost-only private voice UI.
No autonomous external operations and no claimed AI execution. Optional configured
owner executor is a local explicit command; see README.
"""
import datetime as dt
import hashlib
import hmac
import http.server
import json
import os
from pathlib import Path
import secrets
import subprocess
import threading
import urllib.parse

ROOT = Path(__file__).resolve().parent
DATA = Path(os.getenv('RHODIUM_OWNER_DATA', str(Path.home() / 'RhodiumOwnerVoiceData')))
DATA.mkdir(parents=True, exist_ok=True)
AUDIT = DATA / 'events.jsonl'
TOKEN = secrets.token_urlsafe(24)
PORT = int(os.getenv('RHODIUM_OWNER_PORT', '18721'))
EXECUTOR = os.getenv('RHODIUM_OWNER_EXECUTOR', '').strip()
lock = threading.Lock()


def store(event):
    line = json.dumps(event, ensure_ascii=False, sort_keys=True)
    with lock, AUDIT.open('a', encoding='utf-8') as f:
        f.write(line + '\n')


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send_json(self, code, obj):
        data = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(data)

    def authorized(self):
        return hmac.compare_digest(self.headers.get('X-Rhodium-Session', ''), TOKEN)

    def do_GET(self):
        path = urllib.parse.urlsplit(self.path).path
        if path == '/health':
            return self.send_json(200, {'status': 'UP', 'private_localhost': True,
                                        'executor_configured': bool(EXECUTOR),
                                        'execution_mode': 'local-only'})
        if path == '/':
            path = '/index.html'
        if path not in ('/index.html', '/manifest.webmanifest'):
            return self.send_json(404, {'error': 'NOT_FOUND'})
        data = (ROOT / path.lstrip('/')).read_bytes()
        ctype = 'text/html; charset=utf-8' if path.endswith('html') else 'application/manifest+json'
        self.send_response(200)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path != '/api/chat':
            return self.send_json(404, {'error': 'NOT_FOUND'})
        if not self.authorized():
            return self.send_json(401, {'error': 'AUTH_REQUIRED'})
        try:
            n = int(self.headers.get('Content-Length', '0'))
            if not 0 < n <= 8192:
                return self.send_json(413, {'error': 'REQUEST_SIZE_INVALID'})
            req = json.loads(self.rfile.read(n))
            message = req.get('message', '')
            if not isinstance(message, str) or not message.strip() or len(message) > 4000:
                return self.send_json(400, {'error': 'MESSAGE_INVALID'})
            mode = req.get('mode', '')
            if mode != 'owner_private_no_external_release':
                return self.send_json(403, {'error': 'MODE_NOT_ALLOWED'})
            rid = secrets.token_hex(8)
            record = {'when': dt.datetime.now(dt.timezone.utc).isoformat(),
                      'request_id': rid, 'sha256': hashlib.sha256(message.encode()).hexdigest(),
                      'executor_configured': bool(EXECUTOR)}
            if not EXECUTOR:
                record['status'] = 'QUEUED_NOT_EXECUTED'
                store(record)
                return self.send_json(200, {'reply': 'Auftrag protokolliert, aber noch nicht ausgeführt. Der private Owner-Executor ist nicht verbunden.',
                                            'request_id': rid, 'status': 'QUEUED_NOT_EXECUTED'})
            # Opt-in local executor receives text over stdin, never interpolated into shell.
            # This mechanism is disabled by default; the existing box is never modified.
            try:
                completed = subprocess.run([EXECUTOR], input=message, capture_output=True,
                                           text=True, timeout=20, check=False, shell=False)
                record['status'] = 'EXECUTOR_REPLIED' if completed.returncode == 0 else 'EXECUTOR_ERROR'
                record['exit_code'] = completed.returncode
                store(record)
                if completed.returncode != 0:
                    return self.send_json(502, {'error': 'EXECUTOR_ERROR', 'request_id': rid})
                return self.send_json(200, {'reply': completed.stdout[:4000] or 'Executor hat keine Textantwort ausgegeben.',
                                            'request_id': rid, 'status': 'EXECUTOR_REPLIED'})
            except (subprocess.TimeoutExpired, OSError):
                record['status'] = 'EXECUTOR_UNAVAILABLE'
                store(record)
                return self.send_json(503, {'error': 'EXECUTOR_UNAVAILABLE', 'request_id': rid})
        except (ValueError, UnicodeDecodeError):
            return self.send_json(400, {'error': 'BAD_JSON'})


if __name__ == '__main__':
    print('Rhodium Owner Voice V2 – nur lokal')
    print('Adresse: http://127.0.0.1:%d' % PORT)
    print('Sitzungsschlüssel (nur für lokale Tests; nicht weitergeben):', TOKEN)
    print('Kein KI-Modell / kein externer Netzwerkzugang automatisch eingerichtet.')
    http.server.ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()