"""OpenAI-compatible /v1/chat/completions that answers with Claude Haiku 5.5 through `claude -p` (this Mac's Claude Code
login). Lets Hy-Memory use the same memory-writer model as the other systems in the LoCoMo test. Cached by prompt.
Must run in the desktop session (Terminal), where the Keychain login works."""
import hashlib, json, os, subprocess, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
CACHE = Path(__file__).resolve().parent / 'shim_cache'; CACHE.mkdir(exist_ok=True)
SLOTS = threading.BoundedSemaphore(int(os.environ.get('SHIM_PARALLEL', '3')))
LOG = Path(__file__).resolve().parent / 'shim.log'
import shutil
CLAUDE = shutil.which('claude') or 'claude'

def ask(system, user):
    key = hashlib.sha256((system + '\x00' + user).encode()).hexdigest()[:24]
    p = CACHE / f'{key}.json'
    if p.exists():
        return json.loads(p.read_text(encoding='utf-8'))['text']
    env = dict(os.environ, HYPNOS_DISABLE='1', AGENTMEM_DISABLE='1')
    with SLOTS:
        for attempt in range(4):
            r = subprocess.run([CLAUDE, '-p', '--model', 'claude-haiku-5-5', '--output-format', 'json',
                                '--system-prompt', system or 'Follow the instructions exactly.', '--tools', '',
                                '--disable-slash-commands', '--no-session-persistence', '--strict-mcp-config',
                                '--settings', '{"disableAllHooks": true}'], input=user, env=env,
                               capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)
            try:
                d = json.loads(r.stdout)
                if d.get('is_error') or not d.get('result'):
                    raise ValueError(str(d.get('result'))[:200])
                p.write_text(json.dumps({'text': d['result']}), encoding='utf-8')
                with open(LOG, 'a', encoding='utf-8') as f:
                    f.write(time.strftime('%H:%M:%S') + f' call ok {len(user)} chars\n')
                return d['result']
            except (ValueError, KeyError) as e:
                with open(LOG, 'a', encoding='utf-8') as f:
                    f.write(time.strftime('%H:%M:%S') + f' retry {attempt}: {e} {r.stderr[-200:]}\n')
                time.sleep(15 * (attempt + 1))
    raise RuntimeError('claude failed')

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, obj):
        b = json.dumps(obj).encode(); self.send_response(code)
        self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b)))
        self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        self._send(200, {'object': 'list', 'data': [{'id': 'claude-haiku-5-5', 'object': 'model'}]})
    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'{}')
        msgs = req.get('messages', [])
        def text(c):
            return c if isinstance(c, str) else ''.join(x.get('text', '') for x in (c or []) if isinstance(x, dict))
        system = '\n\n'.join(text(m.get('content')) for m in msgs if m.get('role') == 'system')
        user = '\n\n'.join(f"### {m.get('role','user').upper()}\n{text(m.get('content'))}" if m.get('role') != 'user' else text(m.get('content'))
                           for m in msgs if m.get('role') != 'system')
        try:
            out = ask(system, user)
        except Exception as e:
            return self._send(500, {'error': {'message': str(e)}})
        self._send(200, {'id': 'shim', 'object': 'chat.completion', 'model': 'claude-haiku-5-5',
                         'choices': [{'index': 0, 'message': {'role': 'assistant', 'content': out}, 'finish_reason': 'stop'}],
                         'usage': {'prompt_tokens': len(system + user) // 4, 'completion_tokens': len(out) // 4,
                                   'total_tokens': (len(system + user) + len(out)) // 4}})

if __name__ == '__main__':
    print('claude shim on 127.0.0.1:8765', flush=True)
    ThreadingHTTPServer(('127.0.0.1', 8765), H).serve_forever()
