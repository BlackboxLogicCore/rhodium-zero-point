"""External research adapter. No model, tools, file access, or core integration.
Only literal IPv4 loopback is accepted. Inputs/answers stay in process memory.
"""
import http.client
import json
import re
import socket
import time
from urllib.parse import urlsplit

SYSTEM = ('Du bist eine externe lokale Hilfs-KI. Antworte auf Deutsch. '
          'Deine Antworten sind Vorschläge. Du hast keinen Zugriff auf Dateien, '
          'Box-Kerne oder Werkzeuge. Behaupte keine ausgeführten Aktionen oder Tests.')

class DialogError(Exception):
    """Fixed error codes only; never include server responses or input text."""

class LocalModelDialog:
    def __init__(self, endpoint, model):
        try:
            url = urlsplit(endpoint)
            port = url.port
            valid = (url.scheme == 'http' and url.hostname == '127.0.0.1'
                     and url.username is None and url.password is None
                     and url.path == '/v1/chat/completions' and not url.query
                     and not url.fragment and port is not None and 1 <= port <= 65535
                     and endpoint == 'http://127.0.0.1:%d/v1/chat/completions' % port)
        except (TypeError, ValueError):
            valid = False
        if not valid:
            raise DialogError('INVALID_ENDPOINT')
        if not isinstance(model, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/:-]{0,159}', model):
            raise DialogError('INVALID_MODEL_ID')
        self.port = port
        self.model = model

    def complete(self, history):
        if not isinstance(history, list) or not 1 <= len(history) <= 32:
            raise DialogError('INVALID_HISTORY')
        messages = [{'role':'system', 'content':SYSTEM}]
        for index, item in enumerate(history):
            role = 'user' if index % 2 == 0 else 'assistant'
            if (not isinstance(item, dict) or set(item) != {'role', 'content'}
                    or item['role'] != role or not isinstance(item['content'], str)
                    or not 1 <= len(item['content'].strip()) <= 8192):
                raise DialogError('INVALID_HISTORY')
            messages.append(dict(item))
        if messages[-1]['role'] != 'user':
            raise DialogError('INVALID_HISTORY')
        try:
            request = json.dumps({'model':self.model, 'messages':messages,
                                  'stream':False, 'max_tokens':256,
                                  'temperature':0.2}, ensure_ascii=False).encode('utf-8')
        except UnicodeError:
            raise DialogError('INVALID_HISTORY') from None
        if len(request) > 65536:
            raise DialogError('REQUEST_TOO_LARGE')
        # http.client does not consult proxy environment variables or follow redirects.
        connection = http.client.HTTPConnection('127.0.0.1', self.port, timeout=30)
        deadline = time.monotonic() + 30
        try:
            connection.request('POST', '/v1/chat/completions', request,
                               {'Content-Type':'application/json', 'Accept':'application/json'})
            transport_socket = connection.sock
            response = connection.getresponse()
            if response.status != 200:
                raise DialogError('HTTP_STATUS')
            if response.getheader('Content-Type', '').split(';')[0].strip().lower() != 'application/json':
                raise DialogError('INVALID_RESPONSE')
            expected_length = response.length
            if expected_length is not None and expected_length > 524288:
                raise DialogError('RESPONSE_TOO_LARGE')
            chunks, total = [], 0
            while not response.isclosed():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise DialogError('MODEL_UNAVAILABLE')
                if transport_socket is not None:
                    transport_socket.settimeout(remaining)
                part = response.read1(min(16384, 524289 - total))
                if not part:
                    break
                chunks.append(part); total += len(part)
                if total > 524288:
                    raise DialogError('RESPONSE_TOO_LARGE')
            if expected_length is not None and total != expected_length:
                raise DialogError('INVALID_RESPONSE')
            data = json.loads(b''.join(chunks).decode('utf-8'))
        except (OSError, socket.timeout, http.client.HTTPException):
            raise DialogError('MODEL_UNAVAILABLE') from None
        except (ValueError, UnicodeError):
            raise DialogError('INVALID_RESPONSE') from None
        finally:
            connection.close()
        if not isinstance(data, dict) or data.get('model') != self.model:
            raise DialogError('MODEL_MISMATCH')
        choices = data.get('choices')
        if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
            raise DialogError('INVALID_ANSWER')
        choice = choices[0]
        message = choice.get('message')
        if (choice.get('finish_reason') != 'stop' or not isinstance(message, dict)
                or message.get('role') != 'assistant' or message.get('tool_calls')
                or message.get('function_call') or not isinstance(message.get('content'), str)
                or not 1 <= len(message['content'].strip()) <= 32768):
            raise DialogError('INVALID_ANSWER')
        return message['content']


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--endpoint', required=True)
    parser.add_argument('--model', required=True)
    args = parser.parse_args()
    try:
        client = LocalModelDialog(args.endpoint, args.model)
        print('Externe lokale Hilfs-KI. Modellantworten ungeprüft. Keine Werkzeuge. /exit beendet.')
        history = []
        while True:
            prompt = input('Du: ')
            if prompt.strip() == '/exit':
                break
            candidate = history + [{'role':'user', 'content':prompt}]
            try:
                answer = client.complete(candidate)
            except DialogError as error:
                print('Dialog nicht ausgeführt: ' + str(error))
                continue
            print('Hilfs-KI: ' + answer)
            history = (candidate + [{'role':'assistant', 'content':answer}])[-16:]
    except DialogError as error:
        print('Dialog nicht gestartet: ' + str(error))
        return 1
    except (EOFError, KeyboardInterrupt):
        pass
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
