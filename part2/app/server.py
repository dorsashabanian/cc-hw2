"""HTTP API for the lab queue (plain-text bodies).

  GET  /health                  200  ok
  POST /join   {"name": "..."}  200  ticket number, or 400 if the name is rejected
  POST /next                    200  name, or 404 empty

Listen on PORT (default 8000). The queue file is DATA_DIR/queue.txt
(DATA_DIR defaults to /data). main() binds 0.0.0.0; serve() uses the host given.
"""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from app.queue import join, take


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 512


def _make_handler(queue_file: Path):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def _send(self, status: int, text: str) -> None:
            body = text.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_body(self) -> bytes:
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = 0
            return self.rfile.read(length) if length > 0 else b""

        def do_GET(self) -> None:
            if self.path == "/health":
                self._send(200, "ok")
            else:
                self._send(404, "not found")

        def do_POST(self) -> None:
            raw = self._read_body()
            if self.path == "/join":
                try:
                    data = json.loads(raw.decode("utf-8"))
                    name = data["name"]
                    if not isinstance(name, str):
                        raise TypeError("name must be a string")
                    ticket = join(queue_file, name)
                except (ValueError, KeyError, TypeError):
                    self._send(400, "invalid name")
                    return
                self._send(200, str(ticket))
            elif self.path == "/next":
                try:
                    name = take(queue_file)
                except LookupError:
                    self._send(404, "empty")
                    return
                self._send(200, name)
            else:
                self._send(404, "not found")

        def log_message(self, format: str, *args) -> None:
            pass

    return Handler


def serve(host: str, port: int, data_dir: str) -> None:
    """Listen until the process is stopped. Uses join and take from app.queue."""
    os.makedirs(data_dir, exist_ok=True)
    handler = _make_handler(Path(data_dir) / "queue.txt")
    with _Server((host, port), handler) as httpd:
        httpd.serve_forever()


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    data_dir = os.environ.get("DATA_DIR", "/data")
    serve("0.0.0.0", port, data_dir)


if __name__ == "__main__":
    main()
