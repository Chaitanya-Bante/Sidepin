import json, mimetypes, secrets, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .watcher import watch

ROOT = Path(__file__).resolve().parents[1] / "web"
THEME = "/themes/midnight-arcade/"
SHAREWARE = "/themes/digital-design-canon-shareware-installer-screens-hero/"
ASSETS = {
    "/": "index.html",
    **{
        SHAREWARE + x: SHAREWARE[1:] + x
        for x in ("theme.json", "theme.css", "mountain.svg", "alpine.svg", "icons.svg")
    },
    **{"/" + x: x for x in ("layout.css", "app.js", "preferences.js")},
    **{
        THEME + x: THEME[1:] + x
        for x in ("theme.json", "theme.css", "room.svg", "satellite.svg", "pixel.woff2")
    },
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'",
        )
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        super().end_headers()

    def do_GET(self):
        s = self.server
        host = "127.0.0.1:" + str(s.server_port)
        if self.headers.get_all("Host") != [host] or self.headers.get_all(
            "Origin", []
        ) not in ([], ["http://" + host]):
            return self.send_error(403)
        if self.path == "/events":
            if not secrets.compare_digest(
                self.headers.get("X-Sidepin", "").encode(), s.key.encode()
            ):
                return self.send_error(403)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            previous = None
            self.connection.settimeout(10)
            try:
                while True:
                    with s.cv:
                        s.cv.wait_for(lambda: s.state != previous, 25)
                        current = s.state
                    if previous == current:
                        msg = ": heartbeat"
                    else:
                        diff = (
                            current
                            if previous is None
                            else {
                                k: current.get(k)
                                for k in previous.keys() | current.keys()
                                if current.get(k) != previous.get(k)
                            }
                        )
                        msg = "data: " + json.dumps(diff, allow_nan=False)
                    self.wfile.write((msg + "\n\n").encode())
                    previous = current
            except OSError:
                return
        if self.path not in ASSETS:
            return self.send_error(404)
        path = ROOT / ASSETS[self.path]
        try:
            body = path.read_bytes()
        except OSError:
            return self.send_error(404)
        self.send_response(200)
        self.send_header(
            "Content-Type", mimetypes.guess_type(path)[0] or "application/octet-stream"
        )
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class Server(ThreadingHTTPServer):
    def __init__(self, port):
        super().__init__(("127.0.0.1", port), Handler)
        self.key = secrets.token_urlsafe(32)
        self.cv = threading.Condition()
        self.state = {}

    def publish(self, state):
        with self.cv:
            if state != self.state:
                self.state = state
                self.cv.notify_all()

    def run(self, reader):
        threading.Thread(target=self.serve_forever, daemon=True).start()
        print(f"http://127.0.0.1:{self.server_port}/#{self.key}", flush=True)
        watch(reader, self.publish)
