"""python3 server.py [port]   The page, and the doctor behind it. A visitor can only send a spot on Pip and yes or no: no words reach the game or the model."""
import json, os, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs
from game import Game, Refused

def make(game, port, host="127.0.0.1"):
    page = (Path(__file__).parent / "index.html").read_bytes()

    class H(BaseHTTPRequestHandler):
        timeout = 10

        def send(self, status, body, kind="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(status)
            for k, v in (("Content-Type", kind), ("Content-Length", str(len(data))), ("X-Content-Type-Options", "nosniff"), ("Cache-Control", "no-store"), ("Referrer-Policy", "no-referrer")):
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)

        def answer(self, fn):
            try:
                body = fn()
            except Refused as x:
                return self.send(409, {"error": str(x)})
            except (ValueError, TypeError, KeyError, RecursionError):
                return self.send(400, {"error": "bad request"})
            except Exception as x:
                print("request failed:", type(x).__name__, x, file=sys.stderr, flush=True)
                return self.send(500, {"error": "Something broke on the Sprite."})
            self.send(200, body)

        def do_GET(self):
            path, _, query = self.path.partition("?")
            if path == "/":
                return self.send(200, page, "text/html; charset=utf-8")
            if path == "/api/doctor":
                return self.answer(game.status)
            if path == "/api/look":
                return self.answer(lambda: game.look(parse_qs(query)["me"][0]))
            self.send(404, {"error": "not found"})
        do_HEAD = do_GET

        def do_POST(self):
            def run():
                if self.headers.get("Content-Type", "").split(";")[0] != "application/json":        # keeps other sites' forms out
                    raise ValueError
                n = int(self.headers.get("Content-Length", "0"))
                if not 0 < n <= 512:
                    raise ValueError
                q = json.loads(self.rfile.read(n))
                if not isinstance(q, dict):
                    raise ValueError
                me = q.get("me")
                if self.path == "/api/night":
                    return game.night(me)
                if self.path == "/api/bite":
                    return game.bite(me, q.get("id"), q.get("spot"), q.get("big", False))
                if self.path == "/api/promise":
                    return game.promise(me, q.get("spot"))
                if self.path == "/api/forget":
                    return game.forget(me)
                raise Refused("not found")
            self.answer(run)

        def log_message(self, *a):
            pass

    class S(ThreadingHTTPServer):
        daemon_threads, request_queue_size = True, 64
    return S((host, port), H)

if __name__ == "__main__":
    g = Game(os.environ.get("WARD_DIR", Path(__file__).parent / "ward"))
    threading.Thread(target=g.work, daemon=True).start()
    make(g, int(sys.argv[1]) if len(sys.argv) > 1 else 8080, os.environ.get("HOST", "127.0.0.1")).serve_forever()
