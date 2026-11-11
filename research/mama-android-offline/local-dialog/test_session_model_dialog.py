"""Session integration tests over real loopback HTTP; no language model."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from local_model_dialog import LocalModelDialog, DialogError
from session_model_dialog import SessionModelDialog

A, B, C = 'A'*40, 'B'*40, 'C'*40  # Public test identifiers, not credentials.
class ModelFixture(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.requests.append(body)
        if body['messages'][-1]['content']=='slow':
            self.server.entered.set(); self.server.release.wait(5)
        self.send_response(self.server.code); self.send_header('Content-Type','application/json'); self.end_headers()
        self.wfile.write(json.dumps({'model':'fixture-only','choices':[{'finish_reason':'stop','message':{'role':'assistant','content':self.server.answer}}]}).encode())

class SessionTests(unittest.TestCase):
    def setUp(self):
        self.server=ThreadingHTTPServer(('127.0.0.1',0),ModelFixture)
        self.server.requests=[];self.server.code=200;self.server.answer='Öffentliche Testantwort.'
        self.server.entered=threading.Event();self.server.release=threading.Event()
        self.thread=threading.Thread(target=lambda:self.server.serve_forever(poll_interval=.01),daemon=True);self.thread.start()
        client=LocalModelDialog('http://127.0.0.1:%d/v1/chat/completions'%self.server.server_port,'fixture-only')
        self.now=[0.0]
        self.sessions=SessionModelDialog(client,max_sessions=2,ttl_seconds=60,clock=lambda:self.now[0])
    def tearDown(self):
        self.server.release.set(); self.server.shutdown();self.server.server_close();self.thread.join()
    def test_unknown_session_cannot_send(self):
        with self.assertRaisesRegex(DialogError,'SESSION_UNKNOWN'):self.sessions.reply(A,'test')
        self.assertEqual(self.server.requests,[])
    def test_histories_are_isolated_and_responses_labelled(self):
        self.sessions.open(A);self.sessions.open(B)
        result=self.sessions.reply(A,'Wort KIEFER')
        self.assertEqual(result['status'],'MODEL_RESPONSE_UNVERIFIED')
        self.assertEqual(result['text'],self.server.answer)
        self.sessions.reply(B,'Andere Sitzung')
        self.sessions.reply(A,'Welches Wort?')
        self.assertEqual(len(self.server.requests[1]['messages']),2)
        self.assertEqual([m['content'] for m in self.server.requests[2]['messages'][1:]],['Wort KIEFER',self.server.answer,'Welches Wort?'])
    def test_failure_does_not_pollute_history(self):
        self.sessions.open(A);self.server.code=500
        with self.assertRaises(DialogError):self.sessions.reply(A,'Fehlgeschlagene Eingabe')
        self.server.code=200;self.sessions.reply(A,'Neuer Versuch')
        self.assertEqual([m['content'] for m in self.server.requests[-1]['messages'][1:]],['Neuer Versuch'])
    def launch_slow(self):
        errors=[]
        def work():
            try:self.sessions.reply(A,'slow')
            except DialogError as e:errors.append(str(e))
        t=threading.Thread(target=work);t.start()
        self.assertTrue(self.server.entered.wait(3))
        return t,errors
    def test_same_session_busy_other_session_works(self):
        self.sessions.open(A);self.sessions.open(B);t,errors=self.launch_slow()
        try:
            with self.assertRaisesRegex(DialogError,'SESSION_BUSY'):self.sessions.reply(A,'zweite Eingabe')
            self.assertEqual(self.sessions.reply(B,'unabhängig')['text'],self.server.answer)
        finally:self.server.release.set();t.join(5)
        self.assertFalse(t.is_alive());self.assertEqual(errors,[])
    def test_closed_inflight_result_discarded(self):
        self.sessions.open(A);t,errors=self.launch_slow()
        self.sessions.close(A);self.sessions.open(A);self.server.release.set();t.join(5)
        self.assertEqual(errors,['SESSION_UNKNOWN'])
        self.sessions.reply(A,'neue Sitzung')
        self.assertEqual(len(self.server.requests[-1]['messages']),2)
    def test_expired_session_does_not_send(self):
        self.sessions.open(A);self.now[0]=61
        with self.assertRaisesRegex(DialogError,'SESSION_UNKNOWN'):self.sessions.reply(A,'expired')
        self.assertEqual(self.server.requests,[])
    def test_capacity_preserves_other_sessions(self):
        self.sessions.open(A);self.sessions.open(B)
        with self.assertRaisesRegex(DialogError,'SESSION_LIMIT'):self.sessions.open(C)
        self.assertEqual(self.sessions.reply(A,'noch da')['text'],self.server.answer)
    def test_invalid_input_does_not_send(self):
        self.sessions.open(A)
        for prompt in ['', 'x'*1801, None]:
            with self.assertRaises(DialogError):self.sessions.reply(A,prompt)
        self.assertEqual(self.server.requests,[])
    def test_escaped_history_is_trimmed_before_http_request(self):
        self.sessions.open(A)
        first, second = '\x01' * 8000, '\x02' * 3000
        self.server.answer = first
        self.sessions.reply(A, 'erste Frage')
        self.server.answer = second
        self.sessions.reply(A, 'zweite Frage')
        self.server.answer = 'kurz'
        result = self.sessions.reply(A, 'dritte Frage')
        self.assertTrue(result['history_trimmed'])
        self.assertEqual(len(self.server.requests), 3)
        self.assertEqual(
            [m['content'] for m in self.server.requests[-1]['messages'][1:]],
            ['zweite Frage', second, 'dritte Frage'],
        )

    def test_long_answer_returned_intact_but_not_retained(self):
        self.sessions.open(A);self.server.answer='x'*9000
        result=self.sessions.reply(A,'öffentliche Testfrage')
        self.assertEqual(result['text'],self.server.answer);self.assertTrue(result['history_trimmed'])
        self.server.answer='kurz';self.sessions.reply(A,'weitere Frage')
        self.assertEqual(len(self.server.requests[-1]['messages']),2)

if __name__=='__main__':unittest.main(verbosity=2)
