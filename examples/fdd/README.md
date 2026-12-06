# Sensor-sweep FDD (DuckDB)

Only the **Open-FDD sensor-value sweep** rules used on the edge: `SV-STALE`, `SV-RANGE`, `SV-FLATLINE`, `SV-SPIKE`. The SQL files match `examples/edge-microdot/sql/fdd/rules/` (names, columns, SI units).

```bash
python3 -m pip install duckdb==2.0.1
```

## Real FEC data

[`data/fec-sample/`](data/fec-sample/) is six hours of six FEC analog inputs read by Worker Pi 1 (BACpypes3), cut from the Pi's DuckDB history (`GET /api/export/bundle`). The BACnet edge has no units, so [`make_fec_sample.py`](make_fec_sample.py) takes them from the Niagara edge through the central aggregate and converts degF to degC.

```bash
python examples/fdd/run_sensor_sweep.py --parquet examples/fdd/data/fec-sample --replay
```

`--replay` shifts the samples so the newest one is "now", because the rules compare against `CURRENT_TIMESTAMP`. On the committed sample, every rule runs on all six series (SV-RANGE on the four temperatures) and SV-FLATLINE fires on the actuator position input, which stayed within 0.05 % for the last hour.

To run the rules on a fresh bundle from a Pi, unzip it and point `--parquet` at that folder (no `--replay`).

## Synthetic single sample

```bash
python examples/fdd/run_sensor_sweep.py           # fault_rules=none
python examples/fdd/run_sensor_sweep.py --hot     # SV-RANGE
python examples/fdd/run_sensor_sweep.py --stale   # SV-STALE
```

Production rules still run inside **edge-microdot** on each Pi; this folder is an offline lesson on the same SQL.