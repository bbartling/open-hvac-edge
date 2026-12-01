#!/usr/bin/env python3
"""Rebuild the bench models from two edge export.zip files.

    python examples/models/regenerate.py \
        --pi1 worker-pi-1-export.zip --pi2 worker-pi-2-export.zip \
        [--rename names.json]

Each zip comes from ``GET /api/export.zip`` on a Worker Pi (bearer token).
``--rename`` is an optional local JSON map of literal device names to generic
ones, so site-specific names never reach the repo. The central aggregate is
built with the collector's own merge code (``central/central/merge.py``):
one named graph per edge, default graph = union plus provenance.
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "central"))

from central.merge import merge_models, stable_trig, stable_turtle  # noqa: E402

SITE = "bench"
EDGES = (("worker-pi-1-bacnet", "pi1", "worker-pi-1-bacpypes3.ttl"),
         ("worker-pi-2-niagara", "pi2", "worker-pi-2-niagara.ttl"))


def _model(zip_path: Path, rename: dict[str, str]) -> bytes:
    with zipfile.ZipFile(zip_path) as archive:
        text = archive.read("model.ttl").decode("utf-8")
    for old, new in rename.items():
        text = text.replace(f'"{old}"', f'"{new}"')
    return text.encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pi1", type=Path, required=True)
    parser.add_argument("--pi2", type=Path, required=True)
    parser.add_argument("--rename", type=Path)
    parser.add_argument("--out", type=Path, default=HERE)
    args = parser.parse_args()
    rename = json.loads(args.rename.read_text(encoding="utf-8")) if args.rename else {}
    parts = []
    for edge, key, filename in EDGES:
        payload = _model(getattr(args, key), rename)
        (args.out / filename).write_bytes(payload)
        parts.append((SITE, edge, payload))
    merged = merge_models(parts)
    (args.out / "central-aggregated.ttl").write_text(stable_turtle(merged.union), encoding="utf-8", newline="\n")
    (args.out / "central-aggregated.trig").write_text(stable_trig(merged), encoding="utf-8", newline="\n")
    counts = {"edges": merged.edge_triples, "data_union": merged.data_union_triples, "union_with_provenance": len(merged.union)}
    print(json.dumps(counts, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())