# MacFreeSpace

**Visual disk usage analyzer for macOS** — find what's eating your storage with an interactive treemap.

![Python 3.14+](https://img.shields.io/badge/python-3.14%2B-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-0-green)
![macOS](https://img.shields.io/badge/platform-macOS-lightgrey)

MacFreeSpace scans your filesystem and renders a zoomable treemap right in the browser. Click into folders to drill down, spot large files instantly, and reclaim disk space — all without installing heavyweight apps.

## Features

- **Interactive treemap** — D3.js-powered visualization, click any folder to zoom in
- **Real-time progress** — folder sizes stream in via SSE as they're computed, no waiting for a full scan
- **Largest files table** — top 30 biggest files at a glance with one-click navigation
- **Disk usage bar** — total / used / free at the top
- **Light & dark mode** — follows system preference automatically
- **Zero dependencies** — pure Python stdlib server, single HTML file frontend, no npm/pip install needed
- **Low CPU footprint** — lazy loading, throttled workers, lowered process priority (`nice`)

## Quick Start

```bash
# Clone and run — that's it
git clone https://github.com/Vlangf/MacFreeSpace.git
cd macfreespace
python -m macfreespace
```

Your browser opens automatically at `http://127.0.0.1:8484`.

### Options

```
--port PORT    Server port (default: 8484)
--path PATH    Root path to scan (default: ~)
--no-browser   Don't open browser automatically
```

### Install as a tool

```bash
pip install -e .
macfreespace
```

## How It Works

1. **Shallow scan** — the server lists directory contents instantly: files with real sizes, folders as placeholders
2. **SSE streaming** — folder sizes are computed in background threads and streamed to the browser one by one
3. **Progressive rendering** — the treemap updates live as sizes arrive; no need to wait for a full scan

The scanner uses `os.scandir` for speed, reads actual block allocation (`st_blocks * 512`) to handle sparse files, and runs at reduced priority (`nice +10`) to stay out of your way.

## Architecture

```
macfreespace/
  __main__.py    CLI entry point
  server.py      Threaded HTTP server with JSON + SSE endpoints
  scanner.py     Filesystem scanner (shallow scan + streaming size computation)
  static/
    index.html   Single-file frontend (HTML + CSS + JS + D3.js)
```

### API

| Endpoint | Method | Description |
|---|---|---|
| `/api/disk?path=/` | GET | Disk usage stats (total/used/free) |
| `/api/scan?path=~` | GET | Shallow directory listing (instant) |
| `/api/scan-progress?path=~` | GET (SSE) | Streams folder sizes as computed |
| `/api/biggest?path=~&limit=30` | GET | Largest files under path |

## Requirements

- Python 3.14+
- macOS (uses `st_blocks` for real disk usage)

## License

MIT
