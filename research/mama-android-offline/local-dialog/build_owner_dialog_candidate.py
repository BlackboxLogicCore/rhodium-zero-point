"""Pinned-source candidate builder. Never writes the running OwnerDialog."""
import ast
import hashlib
import json
import pathlib

SOURCE=pathlib.Path(r'D:\Rhodium-Tests\RHODIUM-OWNER-DIALOG-20261101')
ROOT=pathlib.Path(r'D:\Rhodium-Tests\OWNER-DIALOG-MODEL-INTEGRATION-20261105-R1')
PIN='ee034df0a36f6234e62e33fce24d69c5fcde807633ac3c53c8e558db722dfb27'
def replace_once(text, old, new):
    if text.count(old)!=1:raise RuntimeError('SOURCE_ANCHOR_MISMATCH')
    return text.replace(old,new,1)
def build():
    raw={name:(SOURCE/name).read_bytes() for name in ('rhodium_owner_dialog.py','index.html','app.js','app.css')}
    if hashlib.sha256(raw['rhodium_owner_dialog.py']).hexdigest()!=PIN:raise RuntimeError('LIVE_SOURCE_CHANGED')
    output=ROOT/'candidate-r2';output.mkdir(exist_ok=False)
    code=raw['rhodium_owner_dialog.py'].decode('utf-8-sig')
    code=replace_once(code,'import datetime as dt', '''import os
from local_model_dialog import LocalModelDialog, DialogError
from session_model_dialog import SessionModelDialog
MODEL_DIALOG=None
if os.environ.get("RHODIUM_LOCAL_MODEL_ENDPOINT") and os.environ.get("RHODIUM_LOCAL_MODEL_ID"):
    MODEL_DIALOG=SessionModelDialog(LocalModelDialog(os.environ["RHODIUM_LOCAL_MODEL_ENDPOINT"],os.environ["RHODIUM_LOCAL_MODEL_ID"]),ttl_seconds=3600)
import datetime as dt''')
    code=replace_once(code,'BASE=Path(r"D:\\Rhodium-Tests\\RHODIUM-OWNER-DIALOG-20261101")','BASE=Path('+repr(str(output))+')')
    code=replace_once(code,'"language_model":"NOT_INSTALLED"','"language_model":"NOT_CONFIGURED_IN_THIS_DIALOG" if MODEL_DIALOG is None else "CONFIGURED_NOT_ACCEPTED"')
    code=replace_once(code,'if time.time()-SESSIONS[k]["at"]>3600:SESSIONS.pop(k,None)', '''if time.time()-SESSIONS[k]["at"]>3600:
                SESSIONS.pop(k,None)
                if MODEL_DIALOG is not None:MODEL_DIALOG.close(k)''')
    code=replace_once(code,'with LOCK:SESSIONS[sid]={"at":time.time(),"csrf":csrf}', '''if MODEL_DIALOG is not None:
                try:MODEL_DIALOG.open(sid)
                except DialogError:
                    return self.send(503,'{"status":"MODEL_SESSION_UNAVAILABLE"}')
            with LOCK:SESSIONS[sid]={"at":time.time(),"csrf":csrf}''')
    code=replace_once(code,'msg=json.loads(self.rfile.read(n)).get("message")', '''doc=json.loads(self.rfile.read(n))
            if not isinstance(doc,dict):raise ValueError("BAD_REQUEST")
            msg=doc.get("message")
            mode=doc.get("mode","rules")
            if mode not in ("rules","local_model"):return self.deny()''')
    code=replace_once(code,'out=dialog(msg)', '''if mode=="local_model":
                if MODEL_DIALOG is None:
                    return self.send(503,'{"status":"MODEL_NOT_CONFIGURED","text":"Lokales Sprachmodell in dieser Oberfläche nicht angebunden."}')
                try:out=MODEL_DIALOG.reply(match.group(1),msg)
                except DialogError as e:
                    return self.send(502,json.dumps({"status":"MODEL_FAILED_CLOSED","code":str(e),"text":"Modellantwort nicht übernommen."}))
            else:out=dialog(msg)''')
    # Read a bounded body before early denial. On Windows, closing a socket with
    # unread request bytes could reset the connection before the 403 was received.
    code=replace_once(code,'    def do_POST(self):\n        if not self.auth()', '    def do_POST(self):\n        try:\n            body_length=int(self.headers.get("Content-Length","-1"))\n            if body_length<3 or body_length>3000:return self.deny()\n            previous_timeout=self.connection.gettimeout()\n            deadline=time.monotonic()+2\n            parts=[];remaining=body_length\n            try:\n                while remaining:\n                    timeout=deadline-time.monotonic()\n                    if timeout<=0:raise ValueError("BODY_TIMEOUT")\n                    self.connection.settimeout(timeout)\n                    block=self.rfile.read1(remaining)\n                    if not block:raise ValueError("INCOMPLETE_BODY")\n                    parts.append(block);remaining-=len(block)\n            finally:self.connection.settimeout(previous_timeout)\n            request_body=b"".join(parts)\n        except (ValueError,OSError):return self.deny()\n        if not self.auth()')
    code=replace_once(code,'doc=json.loads(self.rfile.read(n))','doc=json.loads(request_body)')
    ast.parse(code)
    (output/'rhodium_owner_dialog.py').write_text(code,encoding='utf-8')
    html=raw['index.html'].decode('utf-8-sig')
    html=replace_once(html,'<form id="sendform">','<label><input type="checkbox" id="local_model"/> Externe lokale Hilfs-KI verwenden · Antworten ungeprüft, keine Aktionen</label>\n<form id="sendform">')
    html=replace_once(html,'Keine Fremd-KI eingebunden.','Optionaler lokaler Modellanschluss; dessen Geräte- und Qualitätsabnahme steht aus. Der Modellverlauf gilt nur für diese Sitzung.')
    (output/'index.html').write_text(html,encoding='utf-8')
    js=raw['app.js'].decode('utf-8-sig')
    js=replace_once(js,'async function send(message){','async function send(message,forcedMode){')
    js=replace_once(js,'JSON.stringify({message:text})','JSON.stringify({message:text,mode:forcedMode||($("local_model").checked?"local_model":"rules")})')
    js=replace_once(js,'send(b.dataset.goal)','send(b.dataset.goal,"rules")')
    (output/'app.js').write_text(js,encoding='utf-8')
    (output/'app.css').write_bytes(raw['app.css'])
    for name in ('local_model_dialog.py','session_model_dialog.py'):
        (output/name).write_bytes((ROOT/name).read_bytes())
    # Detect parallel edits before calling this a stable candidate. Originals stay untouched.
    for name,original in raw.items():
        if (SOURCE/name).read_bytes()!=original:raise RuntimeError('PARALLEL_SOURCE_CHANGE')
    result={'status':'CANDIDATE_ONLY_NOT_STARTED','source_sha256':{n:hashlib.sha256(b).hexdigest() for n,b in raw.items()},'candidate_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in output.iterdir()},'live_modified':False,'model_installed':False}
    (ROOT/'CANDIDATE-RECEIPT-R2.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result),flush=True)
if __name__=='__main__':build()
