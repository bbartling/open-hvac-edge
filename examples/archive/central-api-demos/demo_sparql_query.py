#!/usr/bin/env python3
"""POST a SPARQL query to edge-microdot (/sparql). Read-only."""
from __future__ import annotations

import argparse
import json
import os
import sys

import requests

DEFAULT_QUERY = """
SELECT ?s ?label WHERE {
  ?s <http://www.w3.org/2000/01/rdf-schema#label> ?label .
} LIMIT 10
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query", default=DEFAULT_QUERY, help="SPARQL query text")
    parser.add_argument("--base-url", default=os.environ.get("EDGE_BASE_URL", "http://127.0.0.1:8080"))
    args = parser.parse_args()
    url = args.base_url.rstrip("/") + "/sparql"
    headers = {"Content-Type": "application/sparql-query"}
    token = os.environ.get("EDGE_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    response = requests.post(url, data=args.query.encode("utf-8"), headers=headers, timeout=60)
    if not response.ok:
        print(response.status_code, response.text, file=sys.stderr)
        return 1
    # Edge returns JSON binding rows when Accept is unset or JSON.
    try:
        payload = response.json()
    except json.JSONDecodeError:
        print(response.text)
        return 0
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())