# Web server (one thread per connection).
#   GET /         frontend files
#   GET /demos    list of demos
#   GET /stream   SSE stream of demo/frame/error messages from the engine
#   POST /control commands for the engine (load_demo, set_scenario)

import json
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

import config_loader

FRONTEND_DIR = config_loader.REPO_ROOT / "frontend"
KEEPALIVE_SECONDS = 10
MAX_BODY = 64 * 1024

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("image/svg+xml", ".svg")


def make_server(engine, host="0.0.0.0", port=8080):
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    server.engine = engine
    return server


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "GPEdgeAI"

    def log_message(self, fmt, *args):
        pass  # don't print every request

    def do_GET(self):
        path = unquote(urlsplit(self.path).path)
        if path == "/demos":
            self._send_json(200, config_loader.list_demos())
        elif path == "/stream":
            self._stream()
        else:
            self._send_static(path)

    def _send_static(self, path):
        if path == "/":
            path = "/index.html"
        file = (FRONTEND_DIR / path.lstrip("/")).resolve()
        # make sure the path stays inside frontend/
        inside = os.path.commonpath([str(file), str(FRONTEND_DIR.resolve())]) == str(FRONTEND_DIR.resolve())
        if not inside or not file.is_file():
            self._send_json(404, {"error": f"not found: {path}"})
            return
        body = file.read_bytes()
        content_type = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type == "application/javascript":
            content_type += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        cached = path.startswith(("/vendor/", "/assets/"))
        self.send_header("Cache-Control", "public, max-age=86400" if cached else "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def _stream(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        self.close_connection = True

        broadcaster = self.server.engine.broadcaster
        # skip the current error so a new tab doesn't show an old one
        demo_v, frame_seq, error_v = broadcaster.state()
        sent = (-1, -1, error_v)
        try:
            while True:
                news = broadcaster.wait_for_news(sent, KEEPALIVE_SECONDS)
                if news is None:
                    return
                if news == sent:
                    self._write(b": keepalive\n\n")
                    continue
                demo_v, frame_seq, error_v = news
                if demo_v != sent[0] and broadcaster.demo:
                    self._write_event(broadcaster.demo)
                if error_v != sent[2] and broadcaster.error:
                    self._write_event(broadcaster.error)
                frame = broadcaster.frame
                if frame_seq != sent[1] and frame:
                    self._write_event(frame)
                sent = news
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            return  # browser tab closed

    def _write_event(self, text):
        self._write(b"data: " + text.encode("utf-8") + b"\n\n")

    def _write(self, data):
        self.wfile.write(data)
        self.wfile.flush()

    def do_POST(self):
        if urlsplit(self.path).path != "/control":
            self._send_json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                raise ValueError("request too large")
            command = json.loads(self.rfile.read(length) or b"{}")
            self.server.engine.submit(command)
        except (ValueError, json.JSONDecodeError) as e:
            self._send_json(400, {"ok": False, "error": str(e)})
            return
        self._send_json(202, {"ok": True})

    def _send_json(self, code, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

