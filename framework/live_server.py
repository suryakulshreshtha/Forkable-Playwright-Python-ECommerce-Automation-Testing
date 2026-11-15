"""Run ForkMart inside the test process, on a free port, in a background thread.

Why the suite starts its own store instead of expecting one to be running:

* **Nothing to remember.** ``pytest`` on a fresh clone just works.
* **Isolation.** With ``pytest -n 4`` (Module 21) there are four worker
  processes. Each one gets its own store with its own stock and orders, so
  workers cannot trip over each other.
* **Speed.** No network hop, no container to boot.

To test a store that is already running somewhere else, pass its address::

    pytest --base-url http://127.0.0.1:5055
"""

from __future__ import annotations

import logging
import threading

from werkzeug.serving import make_server

from store import create_app


class LiveServer:
    """A ForkMart instance listening on ``http://127.0.0.1:<free port>``."""

    def __init__(self, host: str = "127.0.0.1", port: int = 0, **app_options: object) -> None:
        # Request-per-line logging would drown the test output.
        logging.getLogger("werkzeug").setLevel(logging.ERROR)
        self.app = create_app(**app_options)
        # port=0 asks the operating system for any free port, which is what
        # makes it safe to start several servers at once.
        self._server = make_server(host, port, self.app, threaded=True)
        self.host = host
        self.port: int = self._server.server_port
        self._thread = threading.Thread(
            target=self._server.serve_forever, name="forkmart-live-server", daemon=True
        )

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def start(self) -> LiveServer:
        self._thread.start()
        return self

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)

    # ``with LiveServer() as server:`` starts and reliably stops a store.
    def __enter__(self) -> LiveServer:
        return self.start()

    def __exit__(self, *_exc: object) -> None:
        self.stop()
