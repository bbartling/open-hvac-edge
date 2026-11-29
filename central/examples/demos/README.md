# Central collector demos (prototypes)

Read-only examples that call a running **edge-microdot** instance. They are teaching sketches, not production clients.

## Prerequisites

- An edge box with telemetry (for example the BACnet bench FEC or a container running `examples/edge-microdot`).
- `EDGE_BASE_URL` (default `http://127.0.0.1:8080`). Set a bearer token in `EDGE_TOKEN` when auth is enabled.
- Python 3.10+ with `requests` and (for the pandas demo) `pandas`.

## Scripts

| Script | What it does |
| --- | --- |
| `demo_sparql_query.py` | `POST /sparql` with a SELECT and prints JSON results. |
| `demo_pandas_fdd.py` | Pulls samples for one point via `/api/samples`, builds a DataFrame, flags simple range faults. |
| `demo_fault_export.py` | `GET /api/results` and prints fault rows from the edge DuckDB rules. |
| `demo_ttl_pull.py` | `GET /api/export.zip`, lists archive members, summarizes `model.ttl`. |

`demo_sparql_query.py --base-url http://<collector>:8780/api` queries the collector's union and named graphs when `sparql: true`. Set `EDGE_TOKEN` to the collector token.

None of these scripts issue BACnet writes.