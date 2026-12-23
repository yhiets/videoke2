"""Optional local server (run on the videoke PC instead of Vercel). Stdlib only.

    python local_server.py          ->  http://localhost:5000
    HOST=0.0.0.0 python local_server.py   (para maabot ng phone sa parehong WiFi)
"""
import json
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from api.search import search_songs, check_video

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PAGES = {'/': 'index.html', '/index.html': 'index.html', '/remote.html': 'remote.html'}


class LocalHandler(BaseHTTPRequestHandler):
    def _send(self, status, body, ctype):
        self.send_response(status)
        self.send_header('Content-Type', ctype)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        self._send(404, b'Use the Cloudflare remote endpoint', 'text/plain')

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        if url.path == '/api/search':
            params = urllib.parse.parse_qs(url.query)
            try:
                if 'check' in params:
                    payload = {'result': check_video(params['check'][0])}
                else:
                    payload = {'results': search_songs(params.get('q', [''])[0])}
                self._send(200, json.dumps(payload, ensure_ascii=False).encode('utf-8'),
                           'application/json; charset=utf-8')
            except Exception:
                self._send(502, json.dumps({'error': 'Hindi makakuha ng YouTube results ngayon.'}).encode('utf-8'),
                           'application/json; charset=utf-8')
        elif url.path in PAGES:
            with open(os.path.join(BASE_DIR, PAGES[url.path]), 'rb') as f:
                self._send(200, f.read(), 'text/html; charset=utf-8')
        else:
            self._send(404, b'Not found', 'text/plain; charset=utf-8')


if __name__ == '__main__':
    host = os.environ.get('HOST', '127.0.0.1')
    print('NinzZ Videoke: http://%s:5000' % ('localhost' if host == '127.0.0.1' else host))
    ThreadingHTTPServer((host, 5000), LocalHandler).serve_forever()
