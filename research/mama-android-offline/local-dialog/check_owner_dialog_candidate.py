"""Exercise actual Handler/prune AST with fixture identity and local model HTTP.
No original module startup, Tailscale identity query, core read, or real model.
"""
import ast
import http.client
import json
import pathlib
import re
import secrets
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from local_model_dialog import LocalModelDialog
from session_model_dialog import SessionModelDialog,DialogError
from test_session_model_dialog import ModelFixture
SOURCE=pathlib.Path(sys.argv.pop(1))

class OwnerDialogIntegration(unittest.TestCase):
    def setUp(self):
        self.model=ThreadingHTTPServer(('127.0.0.1',0),ModelFixture)
        self.model.requests=[];self.model.code=200;self.model.answer='Öffentliche Modellserver-Fixture.'
        self.model.entered=threading.Event();self.model.release=threading.Event()
        self.model_thread=threading.Thread(target=lambda:self.model.serve_forever(poll_interval=.01),daemon=True);self.model_thread.start()
        manager=SessionModelDialog(LocalModelDialog('http://127.0.0.1:%d/v1/chat/completions'%self.model.server_port,'fixture-only'))
        self.rules=[]
        def rules(prompt):self.rules.append(prompt);return {'status':'RULE_FIXTURE','text':'Öffentliche Regel-Fixture.'}
        self.scope=dict(BaseHTTPRequestHandler=BaseHTTPRequestHandler,json=json,re=re,secrets=secrets,time=time,
            BASE=SOURCE.parent,OWNER='fixture@example.invalid',ORIGIN='https://fixture.invalid',
            SESSIONS={},LOCK=threading.Lock(),MODEL_DIALOG=manager,DialogError=DialogError,
            state=lambda:{'status':'STATUS_FIXTURE'},dialog=rules)
        module=ast.parse(SOURCE.read_text(encoding='utf-8-sig'))
        nodes=[n for n in module.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in ('Handler','prune')]
        self.assertEqual({n.name for n in nodes},{'Handler','prune'})
        exec(compile(ast.Module(body=nodes,type_ignores=[]),str(SOURCE),'exec'),self.scope)
        self.web=ThreadingHTTPServer(('127.0.0.1',0),self.scope['Handler'])
        self.web_thread=threading.Thread(target=lambda:self.web.serve_forever(poll_interval=.01),daemon=True);self.web_thread.start()
    def tearDown(self):
        self.model.release.set()
        for s,t in [(self.web,self.web_thread),(self.model,self.model_thread)]:s.shutdown();s.server_close();t.join()
    def request(self,method,path,body=None,headers=None):
        c=http.client.HTTPConnection('127.0.0.1',self.web.server_port,timeout=5)
        c.request(method,path,body,headers or {});r=c.getresponse();raw=r.read();h=dict(r.getheaders());status=r.status;c.close()
        return status,h,raw.decode('utf-8')
    def login(self):
        status,headers,page=self.request('GET','/',headers={'Tailscale-User-Login':'fixture@example.invalid'})
        self.assertEqual(status,200)
        cookie=headers['Set-Cookie'].split(';',1)[0]
        csrf=json.loads(re.search(r'<script id="config"[^>]*>(.*?)</script>',page).group(1))['csrf']
        return {'Tailscale-User-Login':'fixture@example.invalid','Cookie':cookie,'X-Rhodium-CSRF':csrf,'Origin':'https://fixture.invalid','Content-Type':'application/json'},page
    def post(self,headers,mode='local_model',text='Öffentliche Testfrage'):
        status,_,raw=self.request('POST','/api/chat',json.dumps({'message':text,'mode':mode}).encode(),headers)
        return status,json.loads(raw)
    def test_missing_auth_and_bad_csrf_do_not_reach_model(self):
        self.assertEqual(self.request('GET','/')[0],403)
        headers,_=self.login();headers['X-Rhodium-CSRF']='invalid'
        self.assertEqual(self.post(headers)[0],403);self.assertEqual(self.model.requests,[])
    def test_wrong_origin_does_not_reach_model(self):
        headers,_=self.login();headers['Origin']='https://other.invalid'
        self.assertEqual(self.post(headers)[0],403);self.assertEqual(self.model.requests,[])
    def test_ui_has_explicit_unchecked_model_mode(self):
        _,page=self.login()
        field=re.search(r'<input[^>]*id="local_model"[^>]*>',page)
        self.assertIsNotNone(field);self.assertNotIn('checked',field.group(0))
    def test_model_mode_transfers_context_through_real_http(self):
        headers,_=self.login();status,answer=self.post(headers,text='Testwort KIEFER')
        self.assertEqual(status,200);self.assertEqual(answer['status'],'MODEL_RESPONSE_UNVERIFIED')
        self.assertEqual(answer['text'],self.model.answer)
        self.post(headers,text='Welches Wort?')
        self.assertEqual(self.model.requests[-1]['messages'][1]['content'],'Testwort KIEFER')
        self.assertEqual(self.rules,[])
    def test_two_browser_sessions_are_isolated(self):
        a,_=self.login();b,_=self.login();self.post(a,text='Sitzung A');self.post(b,text='Sitzung B')
        self.assertEqual(len(self.model.requests),2)
        self.assertEqual(len(self.model.requests[-1]['messages']),2)
    def test_missing_model_is_explicit_and_does_not_stage_research(self):
        self.scope['MODEL_DIALOG']=None;headers,_=self.login();status,answer=self.post(headers)
        self.assertEqual(status,503);self.assertEqual(answer['status'],'MODEL_NOT_CONFIGURED');self.assertEqual(self.rules,[])
    def test_model_failure_is_not_a_success_or_rules_fallback(self):
        headers,_=self.login();self.model.code=500;status,answer=self.post(headers)
        self.assertEqual(status,502);self.assertEqual(answer['status'],'MODEL_FAILED_CLOSED');self.assertEqual(self.rules,[])
    def test_rules_mode_keeps_existing_route(self):
        headers,_=self.login();status,answer=self.post(headers,mode='rules',text='Status')
        self.assertEqual(status,200);self.assertEqual(answer['status'],'RULE_FIXTURE');self.assertEqual(self.rules,['Status']);self.assertEqual(self.model.requests,[])
    def test_unknown_mode_is_denied(self):
        headers,_=self.login();self.assertEqual(self.post(headers,mode='unknown')[0],403);self.assertEqual(self.rules,[])
    def test_incomplete_body_is_bounded_and_denied(self):
        started=time.monotonic()
        c=http.client.HTTPConnection('127.0.0.1',self.web.server_port,timeout=8)
        try:
            c.request('POST','/api/chat',headers={'Content-Length':'100'})
            response=c.getresponse();response.read()
            self.assertEqual(response.status,403)
            self.assertGreater(time.monotonic()-started,1)
            self.assertLess(time.monotonic()-started,8)
            self.assertEqual(self.model.requests,[])
        finally:c.close()
    def test_expired_frontend_session_is_denied(self):
        headers,_=self.login()
        for record in self.scope['SESSIONS'].values():record['at']=time.time()-3601
        self.assertEqual(self.post(headers)[0],403);self.assertEqual(self.model.requests,[])

if __name__=='__main__':unittest.main(verbosity=2)
