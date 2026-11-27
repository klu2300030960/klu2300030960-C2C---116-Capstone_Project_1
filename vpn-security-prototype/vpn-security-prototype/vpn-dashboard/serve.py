"""Serve the compiled React dashboard and forward its three local API requests."""
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

BASE = "http://127.0.0.1:8000"
ROUTES = {"/api/stats", "/api/analyze/normal", "/api/analyze/anomaly"}

class Dashboard(SimpleHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path not in ROUTES:
            return super().do_GET()
        try:
            with urlopen(BASE + path, timeout=25) as response:
                body, status = response.read(), response.status
        except HTTPError as error:
            status, body = error.code, error.read()
        except (URLError, OSError):
            status = 502
            body = json.dumps({"error": "FastAPI is unavailable on port 8000."}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    handler = partial(Dashboard, directory=str(Path(__file__).resolve().parent / "dist"))
    with ThreadingHTTPServer(("127.0.0.1", 5173), handler) as server:
        print("Open http://127.0.0.1:5173 inside Ubuntu. Press Ctrl+C to stop.", flush=True)
        server.serve_forever()
