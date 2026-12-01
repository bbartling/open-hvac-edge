# Bench 223P models (live exports)

Live **223P Turtle** from the two-Pi BACnet bench: Worker Pi 1 (BACpypes3 / BACnet/IP) and Worker Pi 2 (baskStream / Niagara), plus the central collector union.

| File | Source |
| --- | --- |
| `worker-pi-1-bacpypes3.ttl` | `GET /api/export.zip` on Worker Pi 1 (`bacnet` profile) |
| `worker-pi-2-niagara.ttl` | Same on Worker Pi 2 (`niagara` profile) |
| `central-aggregated.ttl` | Central merge of both edges (shared `bacnet://` identity, per-edge provenance) |

**Regenerate:** export fresh TTLs from the Pis, merge with the collector (`central/`), then replace these files. Synthetic teaching graphs remain under `central/examples/two-pi-bench/`.

**Validate:**

```bash
python -m bask_223p validate --data examples/models/worker-pi-1-bacpypes3.ttl
```

The aggregated union may fail full 223P SHACL when the two points files disagree (documented on the collector live-bench note). Per-edge exports are the authoritative edge models.