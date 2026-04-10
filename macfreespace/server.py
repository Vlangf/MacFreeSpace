"""HTTP server with API routes."""

import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from socketserver import ThreadingMixIn
from urllib.parse import urlparse, parse_qs

from . import scanner

STATIC_DIR = Path(__file__).parent / "static"


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


class APIHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        if path == "/":
            self._serve_file("index.html", "text/html")
        elif path == "/api/disk":
            target = params.get("path", ["/"])[0]
            self._json_response(scanner.get_disk_usage(target))
        elif path == "/api/scan":
            target = params.get("path", [str(Path.home())])[0]
            self._json_response(scanner.scan_directory_shallow(target))
        elif path == "/api/scan-progress":
            target = params.get("path", [str(Path.home())])[0]
            self._sse_dir_sizes(target)
        elif path == "/api/biggest":
            target = params.get("path", [str(Path.home())])[0]
            limit = int(params.get("limit", ["50"])[0])
            self._json_response(scanner.get_biggest_files(target, limit))
        else:
            self.send_error(404)

    def _json_response(self, data):
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _sse_dir_sizes(self, path):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        try:
            for item in scanner.compute_dir_sizes(path):
                chunk = f"data: {json.dumps(item)}\n\n"
                self.wfile.write(chunk.encode())
                self.wfile.flush()
            self.wfile.write(b"event: done\ndata: {}\n\n")
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _serve_file(self, filename, content_type):
        filepath = STATIC_DIR / filename
        try:
            body = filepath.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except FileNotFoundError:
            self.send_error(404)

    def log_message(self, format, *args):
        pass


def run(port: int = 8484):
    server = ThreadedHTTPServer(("127.0.0.1", port), APIHandler)
    print(f"MacFreeSpace running at http://127.0.0.1:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.shutdown()
