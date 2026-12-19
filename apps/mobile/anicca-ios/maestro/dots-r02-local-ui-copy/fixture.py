from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import ssl
import sys
import threading
import time

base = Path(sys.argv[1])
lock = threading.Lock()
def event(name, locale=None, status=None):
    row = {"event": name, "locale": locale, "status": status, "monotonic": time.monotonic()}
    with lock, (base / "transport-receipt.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")

local_token = "qa-app-copy-offline-ephemeral"

class LocalCopyHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        return # never persist a body, headers, or URLs
    def reply(self, status, obj):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ssl.SSLError):
            return False
        return True
    def do_GET(self):
        if self.path == "/fixture-ready":
            return self.reply(200, {"ready": True})
        return self.reply(503, {"available": False})
    def do_POST(self):
        size = int(self.headers.get("Content-Length", "0"))
        if size < 0 or size > 8192:
            return self.reply(413, {})
        try:
            body = json.loads(self.rfile.read(size) or b"{}")
        except ValueError:
            return self.reply(400, {})
        if self.path == "/auth/guest":
            if not isinstance(body.get("device_id"), str):
                return self.reply(400, {})
            return self.reply(200, {"token": local_token})
        if self.path != "/manager/ui-copy":
            return self.reply(503, {"available": False})
        loc = body.get("locale")
        intents = body.get("intents")
        if self.headers.get("Authorization") != "Bearer " + local_token or not isinstance(intents, list):
            return self.reply(401, {})
        if loc not in ("es", "de"):
            event("unexpected_locale")
            return self.reply(400, {})
        event("request", loc)
        if loc == "de":
            event("http_failure_before_send", "de", 503)
            return self.reply(503, {"available": False})
        deadline = time.monotonic() + 49
        while not any(base.glob("**/es-pending-share.png")):
            if time.monotonic() >= deadline:
                event("pending_assertion_not_reached", "es", 503)
                return self.reply(503, {"available": False})
            time.sleep(0.075)
        # No real model call. Includes a distinctive valid synthetic label,
        # whitespace-only, empty and absent real intents in the same response.
        strings = {
            "tab.home": "Inicio de prueba",
            "tab.interview": "",
            "tab.share": "\t ",
            "interview.title": " \n ",
            "interview.start": "",
            "growth.title": "  ",
        }
        event("pending_native_screenshot_seen", "es")
        if self.reply(200, {"strings": strings}):
            event("partial_written", "es", 200)
        else:
            event("partial_client_disconnected", "es")

server = ThreadingHTTPServer(("127.0.0.1", int(sys.argv[2])), LocalCopyHandler)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.minimum_version = ssl.TLSVersion.TLSv1_2
ctx.load_cert_chain(sys.argv[3], sys.argv[4])
server.socket = ctx.wrap_socket(server.socket, server_side=True)
server.serve_forever()
