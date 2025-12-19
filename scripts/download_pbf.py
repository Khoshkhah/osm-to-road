#!/usr/bin/env python3
"""Download a PBF file with resume and simple progress reporting.

Usage:
  python scripts/download_pbf.py URL [--output path] [--name filename] [--overwrite]

Examples:
  python scripts/download_pbf.py https://download.geofabrik.de/europe/great-britain-latest.osm.pbf
  python scripts/download_pbf.py https://example.com/region.pbf --output data/region.pbf
"""
from __future__ import annotations

import argparse
import os
import sys
import shutil
import urllib.request
from pathlib import Path


def human(n: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if n < 1024:
            return f"{n:.1f}{unit}"
        n /= 1024
    return f"{n:.1f}TB"


def download_stream(url: str, out_path: Path, overwrite: bool = False) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_suffix(out_path.suffix + ".part")

    existing = tmp_path.stat().st_size if tmp_path.exists() else 0

    headers = {}
    if existing:
        headers['Range'] = f'bytes={existing}-'

    try:
        import requests
        use_requests = True
    except Exception:
        use_requests = False

    if use_requests:
        resp = requests.get(url, stream=True, headers=headers, timeout=30)
        if resp.status_code in (200, 206):
            mode = 'ab' if existing and resp.status_code == 206 else 'wb'
            total = int(resp.headers.get('Content-Length') or 0)
            if resp.status_code == 206:
                total += existing
            downloaded = existing
            with open(tmp_path, mode) as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    if not chunk:
                        continue
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total:
                        pct = downloaded * 100 / total
                        print(f"\r{human(downloaded)} / {human(total)} ({pct:.1f}%)", end='', flush=True)
            print()
        else:
            resp.raise_for_status()
    else:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=30) as r:
            # total may be remaining bytes if Range used
            total = r.getheader('Content-Length')
            total = int(total) + existing if total else 0
            mode = 'ab' if existing else 'wb'
            downloaded = existing
            with open(tmp_path, mode) as f:
                while True:
                    chunk = r.read(8192)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total:
                        pct = downloaded * 100 / total
                        print(f"\r{human(downloaded)} / {human(total)} ({pct:.1f}%)", end='', flush=True)
            print()

    # move into place
    if out_path.exists() and not overwrite:
        print(f"Output {out_path} already exists; use --overwrite to replace.")
        return
    shutil.move(str(tmp_path), str(out_path))
    print(f"Saved to: {out_path}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Download an OSM PBF file with resume/progress")
    p.add_argument('url', help='PBF file URL')
    p.add_argument('--output', '-o', help='Output path (file or directory)', default='data/maps')
    p.add_argument('--name', '-n', help='File name (if output is a directory)')
    p.add_argument('--overwrite', action='store_true', help='Overwrite existing file')
    args = p.parse_args(argv)

    url = args.url
    out = Path(args.output)
    if out.is_dir() or not out.exists() and (args.output == 'data/maps' or args.output.endswith('/')):
        out.mkdir(parents=True, exist_ok=True)
        fname = args.name or Path(urllib.request.urlparse(url).path).name
        if not fname:
            print('Cannot determine filename; supply --name', file=sys.stderr)
            return 2
        out_path = out / fname
    else:
        if out.exists() and out.is_dir():
            print('Output points to a directory; pass --name or give a file path', file=sys.stderr)
            return 2
        out_path = out

    if out_path.exists() and not args.overwrite:
        print(f"File {out_path} already exists. Use --overwrite to replace.")
        return 0

    try:
        download_stream(url, out_path, overwrite=args.overwrite)
    except Exception as e:
        print('Download failed:', e, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
