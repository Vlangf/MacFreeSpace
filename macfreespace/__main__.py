"""CLI entry point for MacFreeSpace."""

import argparse
import threading
import webbrowser
from pathlib import Path

from .server import run


def main():
    parser = argparse.ArgumentParser(description="MacFreeSpace — visual disk usage analyzer for macOS")
    parser.add_argument("--port", type=int, default=8484, help="server port (default: 8484)")
    parser.add_argument("--path", type=str, default=str(Path.home()), help="root path to scan")
    parser.add_argument("--no-browser", action="store_true", help="don't open browser automatically")
    args = parser.parse_args()

    url = f"http://127.0.0.1:{args.port}?path={args.path}"

    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()

    run(port=args.port)


if __name__ == "__main__":
    main()
