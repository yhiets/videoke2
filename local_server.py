"""Optional local server (run on the videoke PC instead of Vercel).

    pip install -r requirements-local.txt
    python local_server.py      ->  http://localhost:5000
"""
import os
from flask import Flask, request, jsonify, send_file
from api.search import search_songs, check_video

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


@app.get('/')
def home():
    return send_file(os.path.join(BASE_DIR, 'index.html'))


@app.get('/api/search')
def api_search():
    try:
        if 'check' in request.args:
            resp = jsonify({'result': check_video(request.args.get('check', ''))})
        else:
            resp = jsonify({'results': search_songs(request.args.get('q', ''))})
    except Exception:
        resp = jsonify({'error': 'Hindi makakuha ng YouTube results ngayon.'})
        resp.status_code = 502
    resp.headers['Cache-Control'] = 'no-store'
    return resp


if __name__ == '__main__':
    # Para magamit ng phone sa parehong WiFi: HOST=0.0.0.0 python local_server.py
    app.run(host=os.environ.get('HOST', '127.0.0.1'), port=5000, debug=False)
