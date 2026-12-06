#!/usr/bin/env python3
"""Cut a small FEC sample from a Worker Pi FDD bundle for the sweep lesson.

    python examples/fdd/make_fec_sample.py --bundle edge-fdd-bundle.zip \
        --model examples/models/worker-pi-1-bacpypes3.ttl [--hours 6]

The bundle is ``GET /api/export/bundle`` from the edge (Open-FDD core tables
as Parquet). Units come from the 223P model (``qudt:hasUnit`` on each
property's BACnet reference); degF is converted to degC so the SQL sees SI.
Only FEC analog inputs are kept, and equipment ids are generic.
"""
from __future__ import annotations

import argparse
import tempfile
import zipfile
from pathlib import Path

import duckdb
from rdflib import Graph

HERE = Path(__file__).resolve().parent
UNITS_SPARQL = """
PREFIX s223: <http://data.ashrae.org/standard223#>
PREFIX qudt: <http://qudt.org/schema/qudt/>
PREFIX ref: <https://brickschema.org/schema/Brick/ref#>
SELECT ?uri ?unit WHERE {
  ?prop s223:hasExternalReference ?r ; qudt:hasUnit ?unit .
  ?r ref:BACnetURI ?uri .
}
"""
SI = {"DEG_F": ("degC", "(value - 32.0) * 5.0 / 9.0"), "DEG_C": ("degC", "value"),
      "PERCENT": ("percent", "value"), "PERCENT_RH": ("percent", "value")}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bundle", type=Path, required=True)
    ap.add_argument("--model", type=Path, required=True)
    ap.add_argument("--hours", type=float, default=6.0)
    ap.add_argument("--out", type=Path, default=HERE / "data" / "fec-sample")
    args = ap.parse_args()
    g = Graph().parse(args.model, format="turtle")
    units = {str(u): str(unit).rsplit("/", 1)[-1] for u, unit in g.query(UNITS_SPARQL)}
    con = duckdb.connect(":memory:")
    con.execute("SET TimeZone = 'UTC'")
    with tempfile.TemporaryDirectory() as tmp:
        zipfile.ZipFile(args.bundle).extractall(tmp)
        con.execute(f"CREATE TABLE s AS SELECT point_key, ts, value FROM read_parquet('{Path(tmp, 'input_sample.parquet').as_posix()}')")
    con.execute("CREATE TABLE u (point_key VARCHAR, unit VARCHAR, expr VARCHAR)")
    for key, unit in units.items():
        if key.startswith("bacnet://5007/analog-input,") and unit in SI:
            con.execute("INSERT INTO u VALUES (?, ?, ?)", [key, *SI[unit]])
    cases = " ".join(f"WHEN u.expr = '{e}' THEN {e}" for _, e in set(SI.values()))
    args.out.mkdir(parents=True, exist_ok=True)
    con.execute(
        f"""
        COPY (
          SELECT 'bench' AS site_id, s.point_key, s.ts, CASE {cases} END AS value
          FROM s JOIN u USING (point_key)
          WHERE s.value IS NOT NULL AND s.ts >= (SELECT max(ts) FROM s) - (? * INTERVAL '1' HOUR)
          ORDER BY s.point_key, s.ts
        ) TO '{(args.out / 'input_sample.parquet').as_posix()}' (FORMAT parquet, COMPRESSION zstd)
        """,
        [args.hours],
    )
    con.execute(
        f"""
        COPY (
          SELECT 'bench' AS site_id, point_key, 'device-5007' AS equipment_id,
                 CASE WHEN unit = 'degC' THEN 'temperature' ELSE 'percent' END AS role, unit
          FROM u ORDER BY point_key
        ) TO '{(args.out / 'point.parquet').as_posix()}' (FORMAT parquet)
        """
    )
    n = con.execute(f"SELECT count(*), count(DISTINCT point_key) FROM read_parquet('{(args.out / 'input_sample.parquet').as_posix()}')").fetchone()
    print(f"wrote {n[0]} samples for {n[1]} points to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())