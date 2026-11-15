"""Run ForkMart on your own machine:  ``python -m store``

Options (all optional)::

    python -m store --port 5055 --host 127.0.0.1
    FORKMART_BUGS=all python -m store            (macOS / Linux)
    $env:FORKMART_BUGS="all"; python -m store    (Windows PowerShell)

Stop the server with Ctrl+C.
"""

from __future__ import annotations

import argparse
import os

from . import bugs, create_app


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m store", description="Run the ForkMart store.")
    parser.add_argument("--host", default=os.environ.get("FORKMART_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("FORKMART_PORT", "5055")))
    args = parser.parse_args()

    app = create_app()
    print(f"\n  ForkMart is open at http://{args.host}:{args.port}")
    print("  Demo shopper: demo@forkmart.test / Demo1234!")
    if bugs.active():
        print(f"  Seeded defects ON: {', '.join(sorted(bugs.active()))}")
    print("  Press Ctrl+C to stop.\n")
    # threaded=True lets the page, its iframe and its API calls be served at once.
    app.run(host=args.host, port=args.port, threaded=True, debug=False)


if __name__ == "__main__":
    main()
