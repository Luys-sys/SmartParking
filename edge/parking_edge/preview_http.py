"""Opt-in, read-only bridge from a replay edge to the loopback API."""
import hmac
import json
import re
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from .preview import read_preview


def current_packet(directory, interval, processor):
    packet = read_preview(directory, interval)
    if not packet:
        return None
    row = packet["rows"][0]
    connection, generation, result = processor.current()
    now = datetime.now(timezone.utc)
    if (connection != "connected" or packet.get("generation") != generation or not result or result[1] != "ok"
            or (now - result[0]).total_seconds() >= interval
            or row["processingStatus"] != "ok" or row["connectionStatus"] != "connected"
            or row["freshness"] != "fresh" or row["sourceMode"] != "rtsp_replay" or not row.get("frameId")):
        return None
    return {
        "lotId": row["lotId"],
        "frameId": row["frameId"],
        "capturedAt": row["observedAt"],
        "publishedAt": row["publishedAt"],
        "expiresAt": row["expiresAt"],
        "spaces": [{"slotId": item["slotId"], "occupancy": item["occupancy"]} for item in packet["rows"]],
        **{key: packet[key] for key in ("png", "vehicles", "faceMasks", "plateMasks", "fixedMasks")},
    }


def start_bridge(token, directory, interval, processor):
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        raise ValueError("Invalid preview token")
    expected = f"Bearer {token}".encode("ascii")

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(2)
            super().setup()

        def log_message(self, *_args):
            pass

        def do_GET(self):
            status, body = 404, b""
            if (self.path == "/snapshot"
                    and hmac.compare_digest(self.headers.get("Authorization", "").encode("latin-1"), expected)):
                status = 503
                try:
                    packet = current_packet(directory, interval, processor)
                    if packet:
                        encoded = json.dumps(packet, separators=(",", ":")).encode("ascii")
                        if len(encoded) <= 2_000_000:
                            status, body = 200, encoded
                except (OSError, ValueError, TypeError, KeyError, IndexError):
                    pass
            self.send_response(status)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if body:
                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError, TimeoutError):
                    pass

    server = ThreadingHTTPServer(("0.0.0.0", 8877), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server
