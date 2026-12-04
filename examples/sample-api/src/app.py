"""Standard-library HTTP application and ECS health contract."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import signal
from threading import Thread
from urllib.parse import urlsplit


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        status, value = {
            "/health": (200, {"status": "ok"}), "/ready": (200, {"ready": True}),
            "/": (200, {"service": os.getenv("APP_NAME", "container-platform-reference")}),
        }.get(path, (404, {"error":"not found"}))
        data = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_request(self, code="-", size="-"):
        print(json.dumps({"http_status":code,"event":"http_request"}),flush=True)


def serve():
    port=int(os.getenv("PORT","8080"))
    with ThreadingHTTPServer(("0.0.0.0", port),Handler) as server:
        def stop(signum, frame):
            Thread(target=server.shutdown,daemon=True).start()
        signal.signal(signal.SIGTERM,stop)
        signal.signal(signal.SIGINT,stop)
        print(json.dumps({"event":"started","port":port}),flush=True)
        server.serve_forever()


if __name__=="__main__":
    serve()
