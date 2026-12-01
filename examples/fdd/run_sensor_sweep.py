#!/usr/bin/env python3
"""Run the Open-FDD sensor-sweep SQL rules (SV-*) in DuckDB.

With no data option, a one-sample synthetic FEC zone temperature is used.
``--parquet DIR`` runs the rules on real edge history instead: a directory
holding ``input_sample.parquet`` and ``point.parquet`` in the Open-FDD core
layout (``GET /api/export/bundle`` on a Worker Pi, or the committed
``data/fec-sample`` cut from Worker Pi 1). ``--replay`` shifts the samples
so the newest one is "now"; the rules compare against CURRENT_TIMESTAMP.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent
RULES = ROOT / "rules"
RULE_IDS = {
    "sv_stale.sql": ("SV-STALE", [1.0, 1.0]),
    "sv_range.sql": ("SV-RANGE", [-40.0, 85.0]),
    "sv_flatline.sql": ("SV-FLATLINE", [1.0, 0.05]),
    "sv_spike.sql": ("SV-SPIKE", [5.0]),
}

SENSOR_HISTORY = """
    CREATE VIEW sensor_history AS
    SELECT p.equipment_id, p.point_key AS series_id, p.role AS sensor_role,
           s.ts AS timestamp_utc, s.value, p.unit
    FROM fdd.input_sample s
    JOIN fdd.point p ON p.site_id = s.site_id AND p.point_key = s.point_key
"""


def _seed(con: duckdb.DuckDBPyConnection, *, stale: bool, out_of_range: bool) -> None:
    con.execute(
        "CREATE TABLE fdd.point (site_id VARCHAR, point_key VARCHAR, equipment_id VARCHAR, role VARCHAR, unit VARCHAR)"
    )
    con.execute("CREATE TABLE fdd.input_sample (site_id VARCHAR, point_key VARCHAR, ts TIMESTAMPTZ, value DOUBLE)")
    con.execute(
        "INSERT INTO fdd.point VALUES "
        "('bench', 'bacnet://5007/analog-input,10014', 'device-5007', 'zone_air_temperature', 'degC')"
    )
    now = datetime.now(timezone.utc)
    ts = now - (timedelta(hours=3) if stale else timedelta(minutes=2))
    value = 120.0 if out_of_range else 22.5
    con.execute(
        "INSERT INTO fdd.input_sample VALUES (?, ?, ?, ?)",
        ["bench", "bacnet://5007/analog-input,10014", ts, value],
    )


def _load_parquet(con: duckdb.DuckDBPyConnection, folder: Path, *, replay: bool) -> None:
    sample = (folder / "input_sample.parquet").as_posix()
    point = (folder / "point.parquet").as_posix()
    con.execute(
        f"CREATE TABLE fdd.point AS SELECT site_id, point_key, equipment_id, role, unit FROM read_parquet('{point}')"
    )
    con.execute(f"CREATE TABLE fdd.input_sample AS SELECT site_id, point_key, ts, value FROM read_parquet('{sample}')")
    if replay:
        con.execute(
            "UPDATE fdd.input_sample SET ts = ts + (CURRENT_TIMESTAMP - (SELECT max(ts) FROM fdd.input_sample))"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stale", action="store_true", help="Synthetic: back-date the sample to trigger SV-STALE")
    parser.add_argument("--hot", action="store_true", help="Synthetic: out-of-range temperature for SV-RANGE")
    parser.add_argument("--parquet", type=Path, help="Folder with input_sample.parquet and point.parquet")
    parser.add_argument("--replay", action="store_true", help="Shift --parquet samples so the newest is now")
    args = parser.parse_args()
    con = duckdb.connect(":memory:")
    # Same as the edge: rules compare TIMESTAMPTZ with CURRENT_TIMESTAMP AT TIME ZONE 'UTC'.
    con.execute("SET TimeZone = 'UTC'")
    con.execute("CREATE SCHEMA IF NOT EXISTS fdd")
    if args.parquet:
        _load_parquet(con, args.parquet, replay=args.replay)
    else:
        _seed(con, stale=args.stale, out_of_range=args.hot)
    con.execute(SENSOR_HISTORY)
    points, samples = con.execute("SELECT count(DISTINCT series_id), count(*) FROM sensor_history").fetchone()
    print(f"series={points}\tsamples={samples}")
    faults: set[str] = set()
    for path in sorted(RULES.glob("*.sql")):
        rule_id, params = RULE_IDS[path.name]
        rows = con.execute(path.read_text(encoding="utf-8"), params).fetchall()
        faulted = [row for row in rows if float(row[3] or 0) > 0]
        if faulted:
            faults.add(rule_id)
        print(f"{path.name}\tassessed={len(rows)}\tfaulted={len(faulted)}")
        for row in faulted:
            print(f"  {rule_id}\t{row[1]}\tfault_hours={float(row[3]):.2f}")
    print("fault_rules=" + (",".join(sorted(faults)) or "none"))
    con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())