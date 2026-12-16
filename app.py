"""Minimal request logger for authorised testing on infrastructure Ali owns.

Logs method, path, headers and body of every request, and reports any request
that arrives after the first one from the same client, so a redirect-follow or
a re-fetch is visible. Nothing is stored beyond the process log.
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8080"))
SEEN = {}


class Handler(BaseHTTPRequestHandler):
    server_version = "recon-log-listener/1.0"

    def _log(self, method):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length)[:4000] if length else b""
        try:
            text = body.decode("utf-8", "replace")
        except Exception:
            text = repr(body)
        client = self.client_address[0]
        SEEN[client] = SEEN.get(client, 0) + 1
        record = {
            "method": method,
            "path": self.path,
            "client": client,
            "request_number_from_client": SEEN[client],
            "headers": dict(self.headers.items()),
            "body_len": length,
            "body": text,
        }
        print("REQ " + json.dumps(record), flush=True)
        payload = json.dumps({"ok": True, "n": SEEN[client]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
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
