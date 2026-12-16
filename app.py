"""Minimal request logger for authorised testing on infrastructure Ali owns.

Logs method, path, headers and body of every request, counts repeat requests
from the same client so a redirect-follow or a re-fetch is visible, and serves
the last 200 records at GET /log as JSON so they can be read without a
dashboard. Nothing is persisted beyond the process memory.
"""
import json
import os
import threading
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8080"))
RECORDS = deque(maxlen=200)
SEEN = {}
LOCK = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    server_version = "recon-log-listener/1.1"

    def _send(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _log(self, method):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length)[:8000] if length else b""
        text = body.decode("utf-8", "replace")
        client = self.client_address[0]
        with LOCK:
            SEEN[client] = SEEN.get(client, 0) + 1
            n = SEEN[client]
            record = {
                "method": method,
                "path": self.path,
                "client": client,
                "n_from_client": n,
                "headers": dict(self.headers.items()),
                "body_len": length,
                "body": text,
            }
            RECORDS.append(record)
        print("REQ " + json.dumps(record), flush=True)
        self._send(200, {"ok": True, "n": n})

    def do_GET(self):
        if self.path.rstrip("/") == "/log":
            with LOCK:
                self._send(200, {"count": len(RECORDS), "records": list(RECORDS)})
            return
        self._log("GET")

    def do_POST(self):
        self._log("POST")

    def do_PUT(self):
        self._log("PUT")

    def do_HEAD(self):
        self._log("HEAD")

    def log_message(self, fmt, *args):
        return


if __name__ == "__main__":
    print("listening on 0.0.0.0:%d" % PORT, flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
