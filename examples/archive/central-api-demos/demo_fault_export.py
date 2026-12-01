#!/usr/bin/env python3
"""Download Open-FDD rule results from edge-microdot (/api/results)."""
from __future__ import annotations

import argparse
import json
import os
import sys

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
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    response = requests.get(
        f"{base}/api/results", params={"limit": args.limit}, headers=_headers(), timeout=60
    )
    if not response.ok:
        print(response.status_code, response.text, file=sys.stderr)
        return 1
    payload = response.json()
    items = payload.get("items") or []
    faults = [row for row in items if str(row.get("status") or "").upper() == "FAULT"]
    print(json.dumps({"count": len(items), "fault_count": len(faults), "faults": faults}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())