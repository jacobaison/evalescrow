"""Minimal local HTTP adapter. Use an independently controlled host or account.

Loopback by default. No TLS, public deployment support, or denial-of-service
hardening. Do not expose to the internet.
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .core import GovernanceError, canonical

MAX_BODY = 512_000

def handler_for(gateway):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Do not write request contents to access logs.
        def _respond(self, status, payload):
            data = canonical(payload)
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        def do_GET(self):
            self._respond(404, {"error": "not found"})
        def do_POST(self):
            if self.path != "/evaluate":
                self._respond(404, {"error": "not found"})
                return
            try:
                if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1:
                    raise ValueError("Unsupported framing")
                size = int(self.headers["Content-Length"])
                if not 0 < size <= MAX_BODY:
                    raise ValueError("Invalid length")
                self.connection.settimeout(5)
                raw = self.rfile.read(size)
                if len(raw) != size:
                    raise ValueError("Truncated body")
                req = json.loads(raw)
                receipt = gateway.evaluate(req)
            except (ValueError, TypeError, GovernanceError, RecursionError, TimeoutError):
                self._respond(400, {"error": "submission refused"})
                return
            except Exception:
                self._respond(500, {"error": "evaluation unavailable"})
                return
            self._respond(200, receipt)
    return Handler

def make_server(gateway, port=0):
    return ThreadingHTTPServer(("127.0.0.1", port), handler_for(gateway))
