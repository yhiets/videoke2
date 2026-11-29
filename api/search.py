"""YouTube karaoke search with playability check.

Self-contained (standard library only) so it works as a Vercel Python function
and can also be imported by local_server.py.

Each result carries:
  playable = True   -> confirmed embeddable, safe to reserve
  playable = False  -> confirmed NOT playable (embed disabled / unavailable / live)
  playable = None   -> could not be verified (treated as NOT reservable by the UI)
"""
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/124.0 Safari/537.36')
VIDEO_ID_RE = re.compile(r'^[A-Za-z0-9_-]{11}$')
MAX_QUERY_LEN = 100
MAX_RESULTS = 10
HTTP_TIMEOUT = 8


def _get(url, timeout=HTTP_TIMEOUT):
    req = urllib.request.Request(url, headers={
        'User-Agent': UA,
        'Accept-Language': 'en-US,en;q=0.9',
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def _extract_initial_data(html):
    m = re.search(r'ytInitialData\s*=\s*', html)
    if not m:
        return None
    try:
        obj, _ = json.JSONDecoder().raw_decode(html[m.end():])
        return obj
    except ValueError:
        return None


def youtube_search(query):
    """Return up to MAX_RESULTS raw candidates: id, title, duration ('' if live)."""
    q = query if 'karaoke' in query.lower() else query + ' karaoke'
    url = 'https://www.youtube.com/results?' + urllib.parse.urlencode({'search_query': q})
    _, body = _get(url)
    data = _extract_initial_data(body.decode('utf-8', 'replace'))
    if data is None:
        # Page layout changed or consent wall: report it, do not pretend "no results".
        raise RuntimeError('Hindi mabasa ang YouTube results page.')

    out, seen = [], set()

    def walk(x, depth=0):
        if depth > 60 or len(out) >= MAX_RESULTS:
            return
        if isinstance(x, dict):
            v = x.get('videoRenderer')
            if isinstance(v, dict):
                vid = v.get('videoId')
                title = ''.join(r.get('text', '') for r in v.get('title', {}).get('runs', []))
                length = v.get('lengthText', {})
                duration = length.get('simpleText', '') if isinstance(length, dict) else ''
                if vid and VIDEO_ID_RE.match(str(vid)) and title.strip() and vid not in seen:
                    seen.add(vid)
                    out.append({'id': vid, 'title': title.strip(), 'duration': duration})
            for z in x.values():
                walk(z, depth + 1)
        elif isinstance(x, list):
            for z in x:
                walk(z, depth + 1)

    walk(data)
    return out[:MAX_RESULTS]


def check_embeddable(video_id):
    """Ask YouTube's oEmbed endpoint whether the video can be embedded.

    Returns (state, reason, title):
      (True,  '',               title)  200 -> public and embeddable
      (False, 'embed_disabled', '')     401 -> owner disabled embedding
      (False, 'unavailable',    '')     404 -> removed / private / not found
      (None,  'unverified',     '')     anything else (timeout, rate limit, 5xx)
    """
    if not VIDEO_ID_RE.match(str(video_id or '')):
        return False, 'unavailable', ''
    url = 'https://www.youtube.com/oembed?' + urllib.parse.urlencode({
        'url': 'https://www.youtube.com/watch?v=' + video_id,
        'format': 'json',
    })
    for _ in range(2):  # one retry for transient failures
        try:
            status, body = _get(url, timeout=6)
            if status == 200:
                title = ''
                try:
                    title = str(json.loads(body.decode('utf-8', 'replace')).get('title', ''))[:200]
                except ValueError:
                    pass
                return True, '', title
        except urllib.error.HTTPError as e:
            if e.code == 401:
                return False, 'embed_disabled', ''
            if e.code == 404:
                return False, 'unavailable', ''
        except Exception:
            pass
    return None, 'unverified', ''


def check_video(video_id):
    """Single-video check, used by the PC to re-verify songs reserved from a phone."""
    playable, reason, title = check_embeddable(video_id)
    return {'id': video_id, 'title': title, 'playable': playable, 'reason': reason}


def search_songs(query):
    q = ' '.join(str(query or '').split())[:MAX_QUERY_LEN]
    if not q:
        return []
    songs = youtube_search(q)
    to_check = [s for s in songs if s['duration']]  # no duration = live/premiere

    results = {}
    if to_check:
        with ThreadPoolExecutor(max_workers=len(to_check)) as pool:
            for s, res in zip(to_check, pool.map(lambda s: check_embeddable(s['id']), to_check)):
                results[s['id']] = res[:2]

    out = []
    for s in songs:
        if s['id'] in results:
            playable, reason = results[s['id']]
        else:
            playable, reason = False, 'live'
        out.append({
            'id': s['id'],
            'title': s['title'],
            'duration': s['duration'],
            'thumbnail': 'https://i.ytimg.com/vi/' + s['id'] + '/mqdefault.jpg',
            'playable': playable,
            'reason': reason,
        })
    return out


class handler(BaseHTTPRequestHandler):
    def _send(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            params = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if 'check' in params:
                self._send(200, {'result': check_video(params['check'][0])})
            else:
                self._send(200, {'results': search_songs(params.get('q', [''])[0])})
        except Exception:
            self._send(502, {'error': 'Hindi makakuha ng YouTube results ngayon.'})
