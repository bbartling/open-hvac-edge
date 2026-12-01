# Sensor-sweep FDD (DuckDB)

Only the **Open-FDD sensor-value sweep** rules used on the edge: `SV-STALE`, `SV-RANGE`, `SV-FLATLINE`, `SV-SPIKE`. SQL files match `examples/edge-microdot/sql/fdd/rules/` (names, columns, SI units).

**Run (in-memory FEC zone temperature):**

```bash
python3 -m pip install duckdb==2.0.1
python examples/fdd/run_sensor_sweep.py
```

**Expected:** four rules execute; `fault_rules=none` on a fresh in-range sample.

**Trigger faults:**

```bash
python examples/fdd/run_sensor_sweep.py --hot    # SV-RANGE
python examples/fdd/run_sensor_sweep.py --stale  # SV-STALE
```

Production rules still run inside **edge-microdot**; this folder is a small offline lesson on the same SQL.