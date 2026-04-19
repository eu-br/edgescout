#!/usr/bin/env python3
"""
EdgeScout Proxy Server — paid plan + AI
Routes:
  /api/*        → API-Football
  /ai           → Anthropic Claude (streaming)
Run: python3 proxy.py YOUR_API_FOOTBALL_KEY YOUR_ANTHROPIC_KEY
Then open: http://localhost:8000
"""

import sys, json, subprocess
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

API_KEY       = sys.argv[1] if len(sys.argv) > 1 else ""
ANTHROPIC_KEY = sys.argv[2] if len(sys.argv) > 2 else ""
API_BASE      = "https://v3.football.api-sports.io"
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
PORT          = 8000

try:
    import requests
    requests.packages.urllib3.disable_warnings()
except ImportError:
    print("Installing requests...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "requests", "--quiet"])
    import requests
    requests.packages.urllib3.disable_warnings()

SESSION = requests.Session()
SESSION.verify = False


class ProxyHandler(BaseHTTPRequestHandler):

    def log_message(self, fmt, *args):
        print(f"[{self.log_date_time_string()}] {fmt % args}")

    def send_cors(self):
        self.send_header("Access-Control-Allow-Origin",  "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-API-Key, anthropic-version")

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_cors()
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)

        # ── Serve index.html ────────────────────────────────────────
        if parsed.path in ("/", "/index.html"):
            try:
                with open("index.html", "rb") as f:
                    body = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_cors()
                self.end_headers()
                self.wfile.write(body)
            except FileNotFoundError:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"index.html not found")
            return

        # ── Proxy /api/* → API-Football ─────────────────────────────
        if parsed.path.startswith("/api/"):
            api_path = parsed.path[4:]
            query    = parsed.query
            url      = f"{API_BASE}{api_path}{'?' + query if query else ''}"
            try:
                resp = SESSION.get(
                    url,
                    headers={"x-apisports-key": API_KEY},
                    timeout=12
                )
                self.send_response(resp.status_code)
                self.send_header("Content-Type", "application/json")
                self.send_cors()
                self.end_headers()
                self.wfile.write(resp.content)
                print(f"  -> {resp.status_code}  {api_path} ({round(len(resp.content)/1024,1)}kb)")
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_cors()
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
                print(f"  -> ERR  {api_path}  {e}")
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)

        # ── Proxy /ai → Anthropic (streaming) ───────────────────────
        if parsed.path == "/ai":
            content_length = int(self.headers.get("Content-Length", 0))
            body           = self.rfile.read(content_length)

            try:
                resp = SESSION.post(
                    ANTHROPIC_URL,
                    headers={
                        "x-api-key":         ANTHROPIC_KEY,
                        "anthropic-version": "2023-06-01",
                        "content-type":      "application/json",
                    },
                    data=body,
                    stream=True,
                    timeout=30
                )

                self.send_response(resp.status_code)
                self.send_header("Content-Type", resp.headers.get("Content-Type", "text/event-stream"))
                self.send_header("Cache-Control", "no-cache")
                self.send_cors()
                self.end_headers()

                for chunk in resp.iter_content(chunk_size=None):
                    if chunk:
                        self.wfile.write(chunk)
                        self.wfile.flush()

                print(f"  -> AI  {resp.status_code}")

            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_cors()
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
                print(f"  -> AI ERR  {e}")
            return

        self.send_response(404)
        self.end_headers()


if __name__ == "__main__":
    if not API_KEY:
        print("Usage: python3 proxy.py YOUR_API_FOOTBALL_KEY YOUR_ANTHROPIC_KEY")
        sys.exit(1)

    print(f"""
╔══════════════════════════════════════════════╗
║       EdgeScout Proxy  —  PAID + AI          ║
╠══════════════════════════════════════════════╣
║  API-Football : {'OK' if API_KEY else 'MISSING'}                          ║
║  Anthropic AI : {'OK' if ANTHROPIC_KEY else 'MISSING — add as 2nd argument'}       ║
║  SSL          : disabled (requests lib)      ║
║  Port         : {PORT}                            ║
║  Open         : http://localhost:{PORT}           ║
╚══════════════════════════════════════════════╝
""")
    server = HTTPServer(("localhost", PORT), ProxyHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nProxy stopped.")
