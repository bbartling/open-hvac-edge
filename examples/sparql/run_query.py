#!/usr/bin/env python3
"""Run a read-only SPARQL SELECT from examples/sparql/queries against a Turtle or TriG file.

A ``.trig`` file (the central collector's dataset) is loaded with its named
graphs, so ``GRAPH ?g { ... }`` patterns see one graph per edge.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rdflib import Dataset, Graph


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="Turtle (.ttl) or TriG (.trig) file to query")
    parser.add_argument("--sparql", type=Path, required=True, help=".rq query file")
    parser.add_argument("--limit", type=int, default=0, help="Max rows to print (0 = all)")
    args = parser.parse_args()
    if args.data.suffix == ".trig":
        graph = Dataset()
        graph.parse(args.data, format="trig")
    else:
        graph = Graph()
        graph.parse(args.data, format="turtle")
    query = args.sparql.read_text(encoding="utf-8")
    rows = list(graph.query(query))
    if args.limit:
        rows = rows[: args.limit]
    for row in rows:
        print("\t".join("" if x is None else str(x) for x in row))
    print(f"# rows={len(rows)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())