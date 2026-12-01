#!/usr/bin/env python3
"""Pull one sensor series from the edge UI API and run a simple range check."""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timedelta, timezone

import pandas as pd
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
    parser.add_argument("--point", required=True, help="Point id (point_key) from /api/points")
    parser.add_argument("--hours", type=float, default=24.0)
    parser.add_argument("--min", type=float, default=15.0, dest="min_v")
    parser.add_argument("--max", type=float, default=30.0, dest="max_v")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    end = datetime.now(timezone.utc)
    start = end - timedelta(hours=args.hours)
    params = {
        "point": args.point,
        "from": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "to": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "limit": 5000,
    }
    response = requests.get(f"{base}/api/samples", params=params, headers=_headers(), timeout=60)
    if not response.ok:
        print(response.status_code, response.text, file=sys.stderr)
        return 1
    items = response.json().get("items") or []
    if not items:
        print("no samples", file=sys.stderr)
        return 1
    frame = pd.DataFrame(items)
    frame["t"] = pd.to_datetime(frame["t"])
    frame["v"] = pd.to_numeric(frame["v"], errors="coerce")
    frame["fault"] = (frame["v"] < args.min_v) | (frame["v"] > args.max_v)
    print(frame[["t", "v", "fault"]].tail(10).to_string(index=False))
    print(f"fault_fraction={frame['fault'].mean():.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())