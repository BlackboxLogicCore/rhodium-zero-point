"""HTTP protocol fixtures only. The fixture is not a language model."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from local_model_dialog import LocalModelDialog, DialogError

class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_POST(self):
        raw = self.rfile.read(int(self.headers['Content-Length']))
        self.server.requests.append((self.path, json.loads(raw)))
        self.send_response(self.server.code)
        self.send_header('Content-Type', 'application/json')
        if self.server.content_length is not None:
            self.send_header('Content-Length', str(self.server.content_length))
        if self.server.code == 302:
            self.send_header('Location', 'https://example.com/never-follow')
        self.end_headers()
        self.wfile.write(self.server.reply)

class TransportTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Fixture)
        self.server.requests = []
        self.server.code = 200
        self.server.content_length = None
        self.reply({'role':'assistant', 'content':'Öffentliche Testantwort.'})
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.client = LocalModelDialog('http://127.0.0.1:%d/v1/chat/completions' % self.server.server_port, 'fixture-only')
    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join()
    def reply(self, message, model='fixture-only', finish='stop'):
        self.server.reply = json.dumps({'model':model, 'choices':[{'finish_reason':finish, 'message':message}]}).encode()
    def test_multiturn_request_and_unicode_answer(self):
        history = [{'role':'user','content':'Merke Wort Baum.'}, {'role':'assistant','content':'Baum'}, {'role':'user','content':'Welches Wort?'}]
        self.assertEqual(self.client.complete(history), 'Öffentliche Testantwort.')
        path, body = self.server.requests[0]
        self.assertEqual(path, '/v1/chat/completions')
        self.assertEqual(body['messages'][1:], history)
        self.assertFalse(body['stream'])
        self.assertNotIn('tools', body)
    def test_complete_content_length_response_is_accepted(self):
        self.server.content_length = len(self.server.reply)
        self.assertEqual(self.client.complete([{'role':'user','content':'test'}]), 'Öffentliche Testantwort.')
    def test_truncated_content_length_is_rejected(self):
        self.server.content_length = len(self.server.reply) + 10
        with self.assertRaisesRegex(DialogError, 'INVALID_RESPONSE'):
            self.client.complete([{'role':'user','content':'test'}])
    def test_invalid_endpoint_rejected(self):
        for endpoint in ['https://127.0.0.1:8000/v1/chat/completions', 'http://localhost:8000/v1/chat/completions', 'http://100.83.139.85:8000/v1/chat/completions', 'http://127.0.0.1:8000/v1/chat/completions?x=1', 'http://x:y@127.0.0.1:8000/v1/chat/completions', 'http://127.0.0.1:8000/other']:
            with self.subTest(endpoint=endpoint), self.assertRaises(DialogError):
                LocalModelDialog(endpoint, 'fixture-only')
    def test_system_and_tool_history_rejected_before_send(self):
        for role in ['system','tool','function']:
            with self.subTest(role=role), self.assertRaises(DialogError):
                self.client.complete([{'role':role,'content':'test'}])
        self.assertEqual(self.server.requests, [])
    def test_empty_or_unbounded_history_rejected(self):
        for h in [[], [{'role':'user','content':''}], [{'role':'user','content':'x'*9000}], [{'role':'user','content':'x'}]*33, [{'role':'user','content':'x','extra':1}]]:
            with self.subTest(history_length=len(h)), self.assertRaises(DialogError): self.client.complete(h)
        self.assertEqual(self.server.requests, [])
    def test_redirect_is_not_followed(self):
        self.server.code = 302
        with self.assertRaisesRegex(DialogError, 'HTTP_STATUS'): self.client.complete([{'role':'user','content':'test'}])
        self.assertEqual(len(self.server.requests), 1)
    def test_model_identity_mismatch_rejected(self):
        self.reply({'role':'assistant','content':'test'}, model='unexpected')
        with self.assertRaisesRegex(DialogError, 'MODEL_MISMATCH'): self.client.complete([{'role':'user','content':'test'}])
    def test_tool_call_rejected(self):
        self.reply({'role':'assistant','content':'test','tool_calls':[{'function':{'name':'delete'}}]})
        with self.assertRaisesRegex(DialogError, 'INVALID_ANSWER'): self.client.complete([{'role':'user','content':'test'}])
    def test_empty_answer_and_truncation_rejected(self):
        for content, finish in [('', 'stop'), ('unfinished', 'length')]:
            self.reply({'role':'assistant','content':content}, finish=finish)
            with self.assertRaises(DialogError): self.client.complete([{'role':'user','content':'test'}])
    def test_large_and_malformed_response_rejected(self):
        for raw in [b'x'*530000, b'{bad', b'{}']:
            self.server.reply = raw
            with self.assertRaises(DialogError): self.client.complete([{'role':'user','content':'test'}])
    def test_connection_failure_is_sanitized(self):
        self.server.shutdown(); self.server.server_close()
        with self.assertRaisesRegex(DialogError, '^MODEL_UNAVAILABLE$'):
            self.client.complete([{'role':'user','content':'test'}])

if __name__ == '__main__': unittest.main(verbosity=2)
