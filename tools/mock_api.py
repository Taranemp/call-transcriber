"""A tiny local API for testing: saves every JSON body it receives to data/received/.

    python tools/mock_api.py                 # always answers 200
    FAIL_RATE=0.5 python tools/mock_api.py   # answers 503 half of the time

Open the saved .json files in your editor: it shows Persian text correctly,
while many terminals scramble right-to-left text.
"""
import json
import os
import random
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

FAIL_RATE = float(os.environ.get("FAIL_RATE", "0"))
OUT_DIR = Path("data/received")


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8")

        if random.random() < FAIL_RATE:
            print("-> simulating a 503", flush=True)
            self.send_response(503)
            self.end_headers()
            return

        try:
            payload = json.loads(body)
        except ValueError:
            print("-> rejected: body is not valid JSON", flush=True)
            self.send_response(400)
            self.end_headers()
            return

        OUT_DIR.mkdir(parents=True, exist_ok=True)
        name = Path(str(payload.get("file_name", "unknown"))).stem + ".json"
        path = OUT_DIR / name
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"received {payload.get('file_name')} -> saved to {path}", flush=True)
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print("mock API listening on http://127.0.0.1:9000/hook", flush=True)
    HTTPServer(("127.0.0.1", 9000), Handler).serve_forever()