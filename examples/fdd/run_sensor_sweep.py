#!/usr/bin/env python3
"""Run Open-FDD sensor-sweep SQL rules (SV-*) on a tiny FEC temperature series in DuckDB."""
from __future__ import annotations

import argparse
import sys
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


def _seed(con: duckdb.DuckDBPyConnection, *, stale: bool, out_of_range: bool) -> None:
    con.execute("CREATE SCHEMA IF NOT EXISTS fdd")
    con.execute(
        """
        CREATE TABLE fdd.point (
            site_id VARCHAR, point_key VARCHAR, equipment_id VARCHAR,
            role VARCHAR, unit VARCHAR
        )
        """
    )
    con.execute(
        """
        CREATE TABLE fdd.input_sample (
            site_id VARCHAR, point_key VARCHAR, ts TIMESTAMPTZ, value DOUBLE
        )
        """
    )
    con.execute(
        """
        INSERT INTO fdd.point VALUES
        ('bench', 'bacnet://5007/analog-input,10014', 'device-5007', 'zone_air_temperature', 'degC')
        """
    )
    now = datetime.now(timezone.utc)
    if stale:
        ts = now - timedelta(hours=3)
    else:
        ts = now - timedelta(minutes=2)
    value = 120.0 if out_of_range else 22.5
    con.execute(
        "INSERT INTO fdd.input_sample VALUES (?, ?, ?, ?)",
        ["bench", "bacnet://5007/analog-input,10014", ts, value],
    )
    con.execute(
        """
        CREATE VIEW sensor_history AS
        SELECT p.equipment_id, p.point_key AS series_id, p.role AS sensor_role,
               s.ts AS timestamp_utc, s.value, p.unit
        FROM fdd.input_sample s
        JOIN fdd.point p ON p.site_id = s.site_id AND p.point_key = s.point_key
        """
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stale", action="store_true", help="Back-date the sample to trigger SV-STALE")
    parser.add_argument("--hot", action="store_true", help="Use an out-of-range temperature for SV-RANGE")
    args = parser.parse_args()
    con = duckdb.connect(":memory:")
    _seed(con, stale=args.stale, out_of_range=args.hot)
    faults: list[str] = []
    for path in sorted(RULES.glob("*.sql")):
        rule_id, params = RULE_IDS[path.name]
        sql = path.read_text(encoding="utf-8")
        rows = con.execute(sql, params).fetchall()
        for row in rows:
            fh = float(row[3] or 0)
            if fh > 0:
                faults.append(rule_id)
        print(f"{path.name}\trows={len(rows)}\tfault_hours={row[3] if rows else 0}")
    print("fault_rules=" + ",".join(sorted(set(faults))) or "none")
    con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())