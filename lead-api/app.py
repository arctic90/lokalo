"""Lokalo lead form: POST /lokalo/lead -> sqlite. No e-mail sending. GET /lokalo/health"""
import os, re, time, sqlite3, hashlib, threading
from flask import Flask, request, jsonify
DB = os.environ.get('LOKALO_DB', './leads.db')
SALT = os.environ.get('LOKALO_SALT', 'lokalo')
ORIGIN = os.environ.get('LOKALO_ORIGIN', 'https://lokalo.earlyedge.cc')
EMAIL_RE = re.compile(r'^[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9.\-]{1,253}\.[A-Za-z]{2,24}$')
_hits, _lock = {}, threading.Lock()
app = Flask(__name__)
def db():
    c = sqlite3.connect(DB, timeout=5)
    c.execute('CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY, created INTEGER, name TEXT, email TEXT, phone TEXT, biz TEXT, msg TEXT, lang TEXT, plan TEXT, consent INTEGER, ip_hash TEXT)')
    return c
def limited(k, lim, win):
    now = time.time()
    with _lock:
        q = [t for t in _hits.get(k, []) if now - t < win]
        if len(q) >= lim: _hits[k] = q; return True
        q.append(now); _hits[k] = q
        if len(_hits) > 20000: _hits.clear()
    return False
@app.after_request
def cors(r):
    r.headers['Access-Control-Allow-Origin'] = ORIGIN; r.headers['Vary'] = 'Origin'; return r
@app.post('/lokalo/lead')
def lead():
    f = request.form; ip = request.headers.get('X-Real-IP') or request.remote_addr or '?'
    iph = hashlib.sha256((SALT + ip).encode()).hexdigest()[:24]
    if limited('ip:' + iph, 5, 600) or limited('all', 200, 3600): return jsonify(ok=False), 429
    if (f.get('website') or '').strip(): return jsonify(ok=True)
    g = lambda k, n: (f.get(k) or '').strip()[:n]
    email = g('email', 254).lower()
    if not EMAIL_RE.match(email) or not g('name', 200) or not f.get('consent'): return jsonify(ok=False), 400
    c = db(); c.execute('INSERT INTO leads(created,name,email,phone,biz,msg,lang,plan,consent,ip_hash) VALUES(?,?,?,?,?,?,?,?,?,?)',
        (int(time.time()), g('name',200), email, g('phone',50), g('biz',200), g('msg',4000), g('lang',5), g('plan',50), 1, iph)); c.commit(); c.close()
    return jsonify(ok=True)
@app.get('/lokalo/health')
def health(): return jsonify(ok=True)
