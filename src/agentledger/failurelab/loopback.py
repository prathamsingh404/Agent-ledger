"""Keep the HTTP destination alive as the parent replaces a worker."""

import threading
import time
from contextlib import contextmanager
from queue import Queue

from ..service import server


@contextmanager
def endpoint(path, s):
    points: Queue = Queue()
    release = threading.Event()
    if s.transport == "sqlite":
        yield None, points, release
        return
    seen = 0

    def observe(barrier, op):
        nonlocal seen
        seen += 1
        pause = barrier == s.barrier and seen == s.occurrence and not release.is_set()
        points.put(("point", barrier, op, time.time(), pause))
        if pause:
            release.wait(s.deadline + 1)

    with server(path / "oracle.db", hook=observe) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        try:
            yield httpd.server_port, points, release
        finally:
            release.set()
            httpd.shutdown()
            thread.join()
