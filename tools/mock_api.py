"""A tiny local API for testing: prints every JSON body it receives.

    python tools/mock_api.py              # always answers 200
    FAIL_RATE=0.5 python tools/mock_api.py   # answers 503 half of the time
"""
import json
import os
import random
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

FAIL_RATE = float(os.environ.get("FAIL_RATE", "0"))


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8")
        if random.random() < FAIL_RATE:
            print("-> simulating a 503", flush=True)
            self.send_response(503)
            self.end_headers()
            return
        print(json.dumps(json.loads(body), ensure_ascii=False, indent=2), flush=True)
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Persian text on Windows consoles
    print("mock API listening on http://127.0.0.1:9000/hook", flush=True)
    HTTPServer(("127.0.0.1", 9000), Handler).serve_forever()