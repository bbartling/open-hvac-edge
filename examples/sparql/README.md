# SPARQL over bench Turtle

Read-only **SELECT** examples against the committed bench models in [`../models/`](../models/). The edge Pis keep SPARQL off to save memory; the central collector is where these queries run in practice.

| Query | Run against | Expected |
| --- | --- | --- |
| [01_points_by_equipment.rq](queries/01_points_by_equipment.rq) | `worker-pi-1-bacpypes3.ttl` | `device-5007` 65, `device-54545` 3 |
| [02_bacnet_refs_with_units.rq](queries/02_bacnet_refs_with_units.rq) | `worker-pi-2-niagara.ttl` | first 5 FEC refs with QUDT units |
| [03_fec_bacnet_ref_count.rq](queries/03_fec_bacnet_ref_count.rq) | either edge | 65 (BACnet edge), 66 (Niagara edge) |
| [04_edge_provenance.rq](queries/04_edge_provenance.rq) | `central-aggregated.ttl` | two edges: `worker-pi-1-bacnet`, `worker-pi-2-niagara` |
| [05_points_per_edge_graph.rq](queries/05_points_per_edge_graph.rq) | `central-aggregated.trig` | one row per named graph: 68 and 71 BACnet refs |
| [06_shared_refs_with_niagara_units.rq](queries/06_shared_refs_with_niagara_units.rq) | `central-aggregated.trig` | 7 FEC analog inputs seen by both edges, with the unit only Niagara carries |

**Run one query:**

```bash
python examples/sparql/run_query.py \
  --data examples/models/central-aggregated.trig \
  --sparql examples/sparql/queries/06_shared_refs_with_niagara_units.rq
```

`run_query.py` loads `.trig` files with their named graphs, so `GRAPH ?g { … }` works.

**Overlap between edges:**

```bash
python examples/sparql/compare_edges.py
```

**Expected:** `shared_fec_refs=65` (same FEC read through BACnet and Niagara).

The same pattern works with `python -m bask_223p query --data … --sparql … --out -`, and against a running collector with `POST /api/sparql` ([central/README.md](../../central/README.md)).