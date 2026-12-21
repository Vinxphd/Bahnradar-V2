#!/usr/bin/env python3
"""Bahnradar-Server (nur Python-Standardbibliothek).
- liefert die Webseite aus public/
- /api/motis/...  Proxy zu Transitous (MOTIS), mit Cache
- /api/marks      gemeinsame Markierungen (nur bis 500 m Entfernung, 10 Minuten gültig)"""
import json, math, os, threading, time, urllib.parse, urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PORT = int(os.environ.get("PORT", 3000))
MOTIS = os.environ.get("MOTIS", "https://api.transitous.org")
PUB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public")
ALLOWED = {"v5/map/trips": 8, "v1/map/stops": 3600}   # Pfad -> Cache in Sekunden
MARK_TTL, MAX_DIST = 600, 550
lock = threading.Lock(); cache = {}; marks = {}

def dist(a, b, c, d):
    r = 6371000; p, q = math.radians(a), math.radians(c)
    x = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(d - b) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(x))

def upstream(path, query):
    url = f"{MOTIS}/api/{path}?{query}"
    now = time.time()
    with lock:
        c = cache.get(url)
        if c and now - c[0] < ALLOWED[path]: return c[1]
    req = urllib.request.Request(url, headers={"User-Agent": "bahnradar/2.2 (privates Projekt)", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as r: data = r.read()
    with lock:
        if len(cache) > 300: cache.clear()
        cache[url] = (now, data)
    return data

def counts():
    now = time.time(); out = {}
    with lock:
        for k in list(marks):
            marks[k] = {c: u for c, u in marks[k].items() if u > now}
            if marks[k]: out[k] = len(marks[k])
            else: del marks[k]
    return out

class H(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json"):
        if not isinstance(body, bytes): body = json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        try:
            if u.path.startswith("/api/motis/"):
                p = u.path[len("/api/motis/"):]
                if p not in ALLOWED: return self.send(404, {"error": "Pfad nicht erlaubt"})
                return self.send(200, upstream(p, u.query))
            if u.path == "/api/marks": return self.send(200, counts())
            f = os.path.normpath(os.path.join(PUB, "index.html" if u.path == "/" else u.path.lstrip("/")))
            if not f.startswith(PUB) or not os.path.isfile(f): return self.send(404, {"error": "nicht gefunden"})
            ct = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css"}.get(os.path.splitext(f)[1], "application/octet-stream")
            with open(f, "rb") as fh: self.send(200, fh.read(), ct)
        except Exception as e:
            self.send(502, {"error": f"Datenquelle nicht erreichbar: {e}"})

    def do_POST(self):
        if self.path != "/api/marks": return self.send(404, {"error": "nicht gefunden"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 2000: raise ValueError("zu groß")
            j = json.loads(self.rfile.read(n))
            key, cid = j["key"], j["client"]
            if not (isinstance(key, str) and isinstance(cid, str) and len(key) < 200 and len(cid) < 60): raise ValueError("ungültig")
            d = dist(float(j["ulat"]), float(j["ulon"]), float(j["lat"]), float(j["lon"]))
            if d > MAX_DIST: return self.send(403, {"error": f"Zu weit weg ({round(d)} m). Markieren geht nur bis 500 m."})
            with lock:
                if key not in marks and len(marks) >= 5000: raise ValueError("zu viele Markierungen")
                marks.setdefault(key, {})[cid] = time.time() + MARK_TTL
            self.send(200, {"ok": True})
        except Exception as e:
            self.send(400, {"error": str(e)})

    def log_message(self, *a): pass

if __name__ == "__main__":
    print(f"Bahnradar läuft auf http://localhost:{PORT}")
    ThreadingHTTPServer(("", PORT), H).serve_forever()
