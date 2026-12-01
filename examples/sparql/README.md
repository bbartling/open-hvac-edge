# SPARQL over bench Turtle

Read-only **SELECT** examples against the committed bench models in `../models/`.

**Run one query:**

```bash
python examples/sparql/run_query.py \
  --data examples/models/worker-pi-1-bacpypes3.ttl \
  --sparql examples/sparql/queries/01_points_by_equipment.rq
```

**Expected (Worker Pi 1):** two equipment nodes; `device-5007` has **65** properties, `device-54545` has **3**.

**Overlap between edges:**

```bash
python examples/sparql/compare_edges.py
```

**Expected:** `shared_fec_refs=65` (same FEC polled through BACnet and Niagara).

**Provenance on the central union:**

```bash
python examples/sparql/run_query.py \
  --data examples/models/central-aggregated.ttl \
  --sparql examples/sparql/queries/04_edge_provenance.rq
```

**Expected:** two rows (`worker-pi-1-bacnet`, `worker-pi-2-niagara`).

Same pattern works with `python -m bask_223p query --data … --sparql … --out -` if you prefer the CLI.