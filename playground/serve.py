"""Startet den Code-Playground lokal und öffnet ihn im Browser.

    python3 playground/serve.py            -> http://127.0.0.1:8000
    python3 playground/serve.py --port 9000 --no-browser

Der Playground ist eine reine statische Seite – alles läuft im Browser.
Der Server liefert nur die Dateien aus (ES-Module brauchen http://, file:// geht nicht).
"""

from __future__ import annotations

import argparse
import functools
import http.server
import threading
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript",
        ".mjs": "text/javascript",
        ".py": "text/plain; charset=utf-8",
    }

    def end_headers(self):
        # Immer die aktuelle Version laden (praktisch beim Weiterentwickeln)
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def log_message(self, format, *args):
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description="Code-Playground lokal starten")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--no-browser", action="store_true", help="Browser nicht automatisch öffnen")
    args = parser.parse_args()

    handler = functools.partial(Handler, directory=str(HERE))
    server = http.server.ThreadingHTTPServer((args.host, args.port), handler)
    url = f"http://{'127.0.0.1' if args.host in ('0.0.0.0', '') else args.host}:{args.port}/"
    print(f"Playground läuft auf {url}  (Strg+C zum Beenden)")
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nBeendet.")


if __name__ == "__main__":
    main()
