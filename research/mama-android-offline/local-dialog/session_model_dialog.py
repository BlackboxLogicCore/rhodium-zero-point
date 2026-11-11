"""Bounded ephemeral histories for an already authenticated owner web handler.
This object is not an authentication mechanism and grants no tool capabilities.
"""
import re
import threading
import time
from local_model_dialog import LocalModelDialog, DialogError

class SessionModelDialog:
    def __init__(self, client, max_sessions=16, ttl_seconds=900, clock=time.monotonic):
        if (not isinstance(client, LocalModelDialog) or not isinstance(max_sessions,int)
                or not 1 <= max_sessions <= 64 or not 1 <= ttl_seconds <= 3600):
            raise DialogError('INVALID_SESSION_CONFIG')
        self.client=client
        self.max_sessions=max_sessions
        self.ttl_seconds=ttl_seconds
        self.clock=clock
        self._lock=threading.Lock()
        self._sessions={}

    def _prune(self):
        now=self.clock()
        for sid in list(self._sessions):
            if now-self._sessions[sid]['at'] >= self.ttl_seconds:
                del self._sessions[sid]

    def open(self, session_id):
        if not isinstance(session_id,str) or not re.fullmatch(r'[A-Za-z0-9_-]{30,60}',session_id):
            raise DialogError('INVALID_SESSION_ID')
        with self._lock:
            self._prune()
            if session_id in self._sessions:
                return  # Never silently reset an existing history or busy request.
            if len(self._sessions)>=self.max_sessions:
                raise DialogError('SESSION_LIMIT')
            self._sessions[session_id]={'at':self.clock(),'history':[],'busy':False}

    def close(self, session_id):
        with self._lock:
            self._sessions.pop(session_id,None)

    def reply(self, session_id, prompt):
        if not isinstance(prompt,str) or not 1 <= len(prompt.strip()) <= 1800:
            raise DialogError('INVALID_INPUT')
        with self._lock:
            self._prune()
            record=self._sessions.get(session_id)
            if record is None:
                raise DialogError('SESSION_UNKNOWN')
            if record['busy']:
                raise DialogError('SESSION_BUSY')
            history=[dict(m) for m in record['history']]
            record['busy']=True
        try:
            candidate=history+[{'role':'user','content':prompt}]
            trimmed=False
            while True:
                try:
                    answer=self.client.complete(candidate)
                    break
                except DialogError as error:
                    # The client raises this before opening the HTTP connection.
                    if str(error) != 'REQUEST_TOO_LARGE' or len(candidate) == 1:
                        raise
                    candidate=candidate[2:]
                    trimmed=True
                except Exception:
                    raise DialogError('MODEL_UNAVAILABLE') from None
            candidate.append({'role':'assistant','content':answer})
            # Preserve whole turns; never truncate the answer returned to the user.
            while candidate:
                try:
                    too_large=(len(candidate)>16 or any(len(m['content'])>8192 for m in candidate)
                               or sum(len(m['content'].encode('utf-8')) for m in candidate)>32768)
                except UnicodeError:
                    raise DialogError('INVALID_ANSWER') from None
                if not too_large:
                    break
                candidate=candidate[2:];trimmed=True
            with self._lock:
                self._prune()
                if self._sessions.get(session_id) is not record:
                    raise DialogError('SESSION_UNKNOWN')
                record['history']=candidate
                record['at']=self.clock()
            return {'status':'MODEL_RESPONSE_UNVERIFIED','text':answer,
                    'model':self.client.model,'history_trimmed':trimmed,
                    'memory':'EPHEMERAL_SESSION_ONLY','actions_executed':False}
        finally:
            with self._lock:
                if self._sessions.get(session_id) is record:
                    record['busy']=False
