from http.server import BaseHTTPRequestHandler, HTTPServer
import json, sys

class Echo(BaseHTTPRequestHandler):
    def do_POST(self):
        clen = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(clen) if clen else b''
        print("==== request ====")
        print("path:", self.path)
        print("---- headers ----")
        for k, v in self.headers.items():
            print(f"  {k}: {v}")
        print("---- body ----")
        print(" ", body.decode('utf-8', errors='replace')[:500])
        sys.stdout.flush()
        resp = json.dumps({"id":"x","object":"chat.completion","created":1,"model":"gpt-5","choices":[{"index":0,"message":{"role":"assistant","content":"echoed"},"finish_reason":"stop"}],"usage":{"prompt_tokens":1,"completion_tokens":1,"total_tokens":2}}).encode()
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length", str(len(resp)))
        self.end_headers()
        self.wfile.write(resp)
    def log_message(self, *a): pass

print("echo server on :8765", flush=True)
HTTPServer(("127.0.0.1", 8765), Echo).serve_forever()
