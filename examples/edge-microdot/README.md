# edge-microdot

**1 GB–class** Raspberry Pi ingest: BACpypes3 (BACnet/IP) or baskStream (Niagara WebSocket), DuckDB history, Open-FDD 5.0.22 sensor sweeps, optional 223P SPARQL, and `GET /api/export.zip`. Microdot replaces FastAPI to keep RAM and import surface small on the edge.

```mermaid
flowchart LR
  Driver[BACnet or Niagara] --> Poll[Poll loop]
  Poll --> DuckDB[(DuckDB :memory:)]
  DuckDB --> API[Microdot HTTP/WS]
  API --> Export[223P TTL + Parquet bundle]
```

## Quick start

```bash
cd examples/edge-microdot
cp .env.example .env
# BACnet: set EDGE_BACNET_ADDRESS to your LAN CIDR (not 0.0.0.0)
# Niagara: set NIAGARA_URL / USER / PASS in .env
docker compose --profile bacnet up -d    # Worker Pi 1
docker compose --profile niagara up -d   # Worker Pi 2
```

Put only the points you need in `var/points.csv` (or mount `./var`). The service **never** maps or polls an entire live controller list.

| Profile | Driver | Notes |
| --- | --- | --- |
| `bacnet` | BACpypes3 | Host networking, UDP 47808; FEC is MS/TP behind a BASrouter |
| `niagara` | baskStream | Read-only WebSocket; polls the points file only |

## Docs

- BACnet pace, Who-Is, reads: [docs/bacnet.md](docs/bacnet.md)
- Optional Modbus: [docs/modbus.md](docs/modbus.md)
- Every HTTP route: [../../docs/api.md](../../docs/api.md)
- Open-FDD SQL rules on the edge: [sql/README.md](sql/README.md) (same SQL as [../fdd/](../fdd/))
- Bench Turtle and SPARQL lessons: [../README.md](../README.md)

## Auth and exports

Copy `EDGE_SECRET_KEY` and `EDGE_USERS` from `.env.example`. API routes need `Authorization: Bearer …`. `GET /api/export.zip` is the 223P model the central collector pulls.

Full configuration table, auth, HTTP routes, DuckDB/Parquet, memory and SD-card notes: [docs/configuration.md](docs/configuration.md). Open-FDD UI contract: [contract/README.md](contract/README.md).