"""Synthetic staging service. No persistence or access to customer data."""

import hashlib
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SOURCE = "sha256:" + hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def route(plan, state):
    if plan not in ("free", "pro", "enterprise") or state not in (
        "active",
        "trial",
        "cancelled",
    ):
        raise ValueError("Unknown subscription")
    return (
        "priority"
        if state == "active" and plan in ("pro", "enterprise")
        else "standard"
    )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/health":
            body = {"status": "ok", "service": "support-tier", "digest": SOURCE}
        else:
            parts = self.path.split("/")
            if len(parts) != 4 or parts[:2] != ["", "route"]:
                return self.send_error(404)
            try:
                body = {"support_tier": route(*parts[2:])}
            except ValueError:
                return self.send_error(400)
        raw = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        print(server.server_port, flush=True)
        server.serve_forever()
