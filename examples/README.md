# Examples index

Small, read-only lessons for the two-Pi bench and central collector. Test and SHACL fixtures (`bacnet_points.csv`, `broken-site.ttl`, `shapes/`, …) stay at this directory root for `pytest`.

## Models (223P Turtle)

| Path | Description |
| --- | --- |
| [models/worker-pi-1-bacpypes3.ttl](models/worker-pi-1-bacpypes3.ttl) | Worker Pi 1 — BACnet/IP (FEC device **5007**) |
| [models/worker-pi-2-niagara.ttl](models/worker-pi-2-niagara.ttl) | Worker Pi 2 — Niagara / baskStream |
| [models/central-aggregated.ttl](models/central-aggregated.ttl) | Central union with edge provenance |
| [models/central-aggregated.trig](models/central-aggregated.trig) | Same dataset, one named graph per edge |
| [models/VALIDATION.md](models/VALIDATION.md) | Official 223P SHACL results for all three |
| [bench-scan.ttl](bench-scan.ttl) | Synthetic BACnet scan for unit tests (`reconcile` CLI) |

## SPARQL

[sparql/README.md](sparql/README.md) — run queries with `sparql/run_query.py` or `python -m bask_223p query`.

## FDD (sensor sweeps)

[fdd/README.md](fdd/README.md) — DuckDB `SV-*` rules on real FEC history from Worker Pi 1 (`run_sensor_sweep.py --parquet data/fec-sample --replay`).

## Edge services

| Path | Role |
| --- | --- |
| [edge-microdot/](edge-microdot/) | **Production Pi image** (Microdot, DuckDB, Open-FDD 5.0.22) |
| [live-ingest/](live-ingest/) | Laptop/VM FastAPI variant with a richer SPARQL playground |

## Archive

[archive/README.md](archive/README.md) — retired playgrounds, notebooks, and central API sketches.