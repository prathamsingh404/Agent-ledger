"""Local loopback test fixture only. No authentication or arbitrary URLs."""

import http.client
import json
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .effects import Rejected
from .identity import canonical
from .provider import Destination


def server(
    path,
    port=0,
    fault="",
    visibility=0,
    delay=0,
    host="127.0.0.1",
    hook=lambda *a: None,
):
    d = Destination(path, hook, fault=fault, visibility=visibility, delay=delay)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            try:
                self.connection.settimeout(3)
                size = int(self.headers["Content-Length"])
                if not 0 < size <= 1048576:
                    raise ValueError()
                data = json.loads(self.rfile.read(size))
                if self.path == "/identity":
                    value = {"generation": d.generation}
                elif self.headers.get("X-Generation") != d.generation:
                    self.send_error(412)
                    return
                elif self.path == "/lookup":
                    value = d.lookup(**data)
                elif self.path == "/send":
                    value = d.send(**data)
                else:
                    raise ValueError()
                raw = canonical(value).encode()
            except TimeoutError:
                self.connection.shutdown(socket.SHUT_RDWR)
                return
            except Rejected:
                self.send_error(409)
                return
            except (KeyError, TypeError, ValueError):
                self.send_error(400)
                return
            try:
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
                # The client may be killed while the server owns the receipt.
                self.close_connection = True

    return ThreadingHTTPServer((host, port), Handler)


class HTTP:
    def __init__(self, port, timeout=5):
        self.timeout = timeout
        self.port = port
        self.generation = self.request("/identity", {})["generation"]
        self.identity = f"loopback:{port}:{self.generation}"

    def request(self, path, body):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=self.timeout)
        try:
            conn.request(
                "POST",
                path,
                canonical(body).encode(),
                {"X-Generation": getattr(self, "generation", "")},
            )
            res = conn.getresponse()
            if res.status == 409:
                raise Rejected()
            if res.status != 200:
                raise ConnectionError()
            return json.loads(res.read(1048576))
        finally:
            conn.close()

    def lookup(self, op, fp):
        return self.request("/lookup", dict(op=op, fp=fp))

    def send(self, op, fp, key, arg, attempt, ttl, deadline):
        return self.request(
            "/send",
            dict(
                op=op,
                fp=fp,
                key=key,
                arg=arg,
                attempt=attempt,
                ttl=ttl,
                deadline=deadline,
            ),
        )


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--container", action="store_true")
    p.add_argument("--lost", action="store_true")
    a = p.parse_args()
    with server(
        "fixture.db",
        8057,
        "lost" if a.lost else "",
        host="0.0.0.0" if a.container else "127.0.0.1",
    ) as httpd:
        httpd.serve_forever()
