#!/usr/bin/env python3
"""Print BACnet ref overlap between Worker Pi 1 and Worker Pi 2 bench exports."""
from __future__ import annotations

from pathlib import Path

from rdflib import Graph

QUERY = """
PREFIX ref: <https://brickschema.org/schema/Brick/ref#>
PREFIX s223: <http://data.ashrae.org/standard223#>
SELECT DISTINCT ?ref WHERE {
  ?point s223:hasExternalReference ?ext .
  ?ext ref:BACnetURI ?ref .
  FILTER(STRSTARTS(STR(?ref), "bacnet://5007/"))
}
"""


def refs_in(path: Path) -> set[str]:
    graph = Graph()
    graph.parse(path, format="turtle")
    return {str(row[0]) for row in graph.query(QUERY)}


def main() -> int:
    root = Path(__file__).resolve().parents[1] / "models"
    left = refs_in(root / "worker-pi-1-bacpypes3.ttl")
    right = refs_in(root / "worker-pi-2-niagara.ttl")
    shared = left & right
    print(f"worker-pi-1-bacpypes3 refs={len(left)}")
    print(f"worker-pi-2-niagara refs={len(right)}")
    print(f"shared_fec_refs={len(shared)}")
  # Expected on the live bench: most polled points align on the same FEC objects.
    return 0 if shared else 1


if __name__ == "__main__":
    raise SystemExit(main())