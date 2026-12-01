#!/usr/bin/env python3
"""Fetch /api/export.zip from an edge Pi and summarize model.ttl."""
from __future__ import annotations

import argparse
import io
import os
import sys
import zipfile

import requests


def _headers() -> dict[str, str]:
    headers: dict[str, str] = {}
    token = os.environ.get("EDGE_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=os.environ.get("EDGE_BASE_URL", "http://127.0.0.1:8080"))
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    response = requests.get(f"{base}/api/export.zip", headers=_headers(), timeout=120)
    if not response.ok:
        print(response.status_code, response.text, file=sys.stderr)
        return 1
    with zipfile.ZipFile(io.BytesIO(response.content)) as zf:
        names = zf.namelist()
        print("members:", ", ".join(names))
        if "model.ttl" not in names:
            print("model.ttl missing from archive", file=sys.stderr)
            return 1
        ttl = zf.read("model.ttl").decode("utf-8", errors="replace")
        lines = ttl.splitlines()
        print(f"model.ttl: {len(lines)} lines, {len(ttl)} bytes")
        for line in lines[:20]:
            print(line)
        if len(lines) > 20:
            print("…")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())