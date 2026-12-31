#!/usr/bin/env python3
"""Zero-dependency mobile dashboard HTTP server for controlling yt-usa-auto-studio from Android."""

from __future__ import annotations

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from run_pipeline import HISTORY_PATH, load_config, run_single
from studio.scheduler import compute_next_usa_slots, load_history

ROOT = Path(__file__).resolve().parent
DASHBOARD_DIR = ROOT / "dashboard"


class StudioHandler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/api/status":
            cfg = load_config()
            history = load_history(HISTORY_PATH)
            slots = compute_next_usa_slots(
                cfg.get("usa_publish_times_local", ["11:00", "17:00", "20:00"]),
                count=5,
                usa_tz_name=cfg.get("usa_timezone", "America/New_York"),
            )
            self._send_json(200, {"config": cfg, "history": history[-15:][::-1], "slots": slots})
            return

        rel = "index.html" if self.path in ("/", "") else self.path.lstrip("/").split("?", 1)[0]
        target = (DASHBOARD_DIR / rel).resolve()
        if not str(target).startswith(str(DASHBOARD_DIR.resolve())) or not target.exists():
            self._send_json(404, {"error": "Not found"})
            return

        mime, _ = mimetypes.guess_type(str(target))
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{mime or 'text/html'}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/api/generate":
            self._send_json(404, {"error": "Unknown endpoint"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}
        res = run_single(
            topic=body.get("topic") or None,
            niche=body.get("niche") or None,
            video_format=body.get("format") or None,
            do_upload=bool(body.get("upload", False)),
        )
        self._send_json(200, {"ok": True, "result": res})


def main() -> None:
    port = 8787
    server = HTTPServer(("0.0.0.0", port), StudioHandler)
    print(f"USA YT Studio Mobile Dashboard running at http://0.0.0.0:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()
