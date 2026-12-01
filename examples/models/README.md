# Bench 223P models (live exports)

Live **223P Turtle** from the two-Pi BACnet bench, plus the central collector's aggregate. Exported 2026-12-01 from both Pis on `main`; validation results are in [VALIDATION.md](VALIDATION.md).

| File | What it is |
| --- | --- |
| [worker-pi-1-bacpypes3.ttl](worker-pi-1-bacpypes3.ttl) | **BACnet edge.** Worker Pi 1 reads the bench FEC directly with BACpypes3 (BACnet/IP through a BASrouter to MS/TP) and builds this model on the Pi. 68 points. |
| [worker-pi-2-niagara.ttl](worker-pi-2-niagara.ttl) | **Niagara ingest.** Worker Pi 2 reads the same FEC through a Niagara station over baskStream WebSockets (read-only). 71 BACnet-bound points plus 7 Niagara-only, with QUDT units from the station. |
| [central-aggregated.ttl](central-aggregated.ttl) | **Data lake view.** Union of both edges keyed on shared `bacnet://` identity, with provenance per edge. |
| [central-aggregated.trig](central-aggregated.trig) | Same dataset as TriG: default graph is the union, one named graph per edge (`urn:central:graph:bench:<edge>`). |

## How a model gets here

1. Each Pi serves its model at `GET /api/model.ttl` and `GET /api/export.zip` (bearer token from `POST /auth/token`). Nothing leaves the Pi unless it is pulled, or `EDGE_PUBLISH_ENABLED` pushes it.
2. The central collector (`central/`) pulls each `export.zip`, skolemizes blank nodes per edge, and stores each edge as a named graph.
3. [`regenerate.py`](regenerate.py) does step 2 offline from two downloaded zips and writes the four files above:

```bash
python examples/models/regenerate.py --pi1 pi1-export.zip --pi2 pi2-export.zip --rename names.json
```

`--rename` is a local JSON map from site device names to generic ones. Keep it out of git.

## Validate

```bash
python -m bask_223p validate --data examples/models/worker-pi-1-bacpypes3.ttl --cross-check pyshacl
```

OntoEnv builds the offline 223P import closure and Shifty runs the official shapes. Both edge models conform. The aggregate does not, because the two edges type some properties differently; [VALIDATION.md](VALIDATION.md) lists every count.

## Query

SPARQL examples, including named-graph queries over the `.trig`: [../sparql/](../sparql/).