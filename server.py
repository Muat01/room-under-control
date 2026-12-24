"""Home server: stores readings and events in CSV files and shows the live dashboard. Standard library only.
python server.py            then open http://localhost:8000
Anyone on your home network can open it, so do not forward the port to the internet."""
import argparse, csv, json, math, threading
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
RANGE = {"temperature": (-20, 60), "humidity": (0, 100), "co2": (300, 10000)}
EVENTS = {"in", "out", "window_open", "window_closed", "ac_on", "ac_off"}


class Store:
    def __init__(self, folder):
        self.dir, self.lock = Path(folder), threading.Lock()
        self.dir.mkdir(parents=True, exist_ok=True)

    def _append(self, name, head, rows):
        with self.lock:
            p = self.dir / name
            new = not p.exists()
            with open(p, "a", newline="") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(head)
                w.writerows(rows)

    def add_readings(self, items, now=None):
        now, rows = now or datetime.now(), []
        if not isinstance(items, list) or len(items) > 500:
            raise ValueError("send a list of at most 500 readings")
        for r in items:
            v = {}
            for k, (lo, hi) in RANGE.items():
                if r.get(k) is not None:
                    x = float(r[k])
                    if math.isfinite(x) and lo <= x <= hi:      # a value outside this is a sensor fault
                        v[k] = round(x, 2)
            age = float(r.get("age_s", 0))
            if v and 0 <= age < 7 * 86400:
                rows.append([(now - timedelta(seconds=age)).strftime("%Y-%m-%d %H:%M:%S")] + [v.get(k, "") for k in RANGE])
        self._append("log.csv", ["time", *RANGE], rows)
        return len(rows)

    def add_event(self, label, now=None):
        if label not in EVENTS:
            raise ValueError("unknown event")
        self._append("events.csv", ["time", "event"], [[(now or datetime.now()).strftime("%Y-%m-%d %H:%M:%S"), label]])

    def _read(self, name, since):
        p = self.dir / name
        if not p.exists():
            return []
        with self.lock, open(p, newline="") as f:
            return [r for r in csv.DictReader(f) if r["time"] >= since]

    def state(self, hours=24, now=None):
        since = ((now or datetime.now()) - timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S")
        learned = self.dir / "learned.json"
        return dict(readings=sorted(self._read("log.csv", since), key=lambda r: r["time"]), events=self._read("events.csv", since),
                    learned=json.loads(learned.read_text()) if learned.exists() else None)


def handler(store):
    class H(BaseHTTPRequestHandler):
        def out(self, code, body, kind="application/json"):
            b = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store")
            self.end_headers(); self.wfile.write(b)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/":
                return self.out(200, (ROOT / "docs" / "index.html").read_bytes(), "text/html; charset=utf-8")
            if path == "/api/state":
                return self.out(200, store.state())
            self.out(404, {"error": "not found"})

        def do_POST(self):
            try:
                n = int(self.headers.get("Content-Length", 0))
                if n > 200_000:
                    return self.out(413, {"error": "too large"})
                if "json" not in self.headers.get("Content-Type", ""):      # a web page elsewhere cannot send this without asking
                    return self.out(415, {"error": "send application/json"})
                body = json.loads(self.rfile.read(n))
                if self.path == "/api/readings":
                    return self.out(200, {"stored": store.add_readings(body)})
                if self.path == "/api/event":
                    store.add_event(body["event"]); return self.out(200, {"ok": True})
                self.out(404, {"error": "not found"})
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                self.out(400, {"error": str(e)})

        def log_message(self, *a):
            pass
    return H


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--port", type=int, default=8000); a.add_argument("--data", default=str(ROOT / "data" / "my_room")); a = a.parse_args()
    print(f"Dashboard: http://localhost:{a.port}   data: {a.data}")
    ThreadingHTTPServer(("0.0.0.0", a.port), handler(Store(a.data))).serve_forever()
