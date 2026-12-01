# Validation report: bench 223P models

Fresh exports taken 2026-12-01 from both Worker Pis running `main` at `346ea8c`, pulled with an authenticated `GET /api/export.zip`. The central aggregate was built from those two files with the collector's merge code (`central/central/merge.py`) by [`regenerate.py`](regenerate.py). Device names were replaced with generic ones; no addresses, hostnames, or tokens are in these files.

## Method

- **Official 223P SHACL (authoritative):** `python -m bask_223p validate --data <file> --cross-check pyshacl`. OntoEnv 0.6.4 builds the offline import closure, then Shifty 0.6.0 runs with `minimum_severity="Violation"`. The shapes file is the vendored `open223.info/223p.ttl`, sha256 `08f80bd6e15052f28cdfd354bdf46ff96e5e1afdba36a4dbed5186fc1ea51c41`.
- **pySHACL 0.40.2 cross-check:** `advanced=True`, `inference="none"`, against the same closure. It is recorded only and never sets `conforms` (see [docs/cli.md](../../docs/cli.md)).

## Results

| File | Triples | Shifty conforms | Shifty violations | Shifty warnings | pySHACL violations | pySHACL warnings |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| [worker-pi-1-bacpypes3.ttl](worker-pi-1-bacpypes3.ttl) | 1,760 | **yes** | 0 | 15 | 0 | 15 |
| [worker-pi-2-niagara.ttl](worker-pi-2-niagara.ttl) | 1,895 | **yes** | 0 | 62 | 65 | 62 |
| [central-aggregated.ttl](central-aggregated.ttl) | 2,215 | no | 99 | 62 | 118 | 62 |

All warnings are the same advisory shape: an `ObservableProperty` is usually referred to by a `Sensor` through `observes`. The edges export properties without sensor objects.

### Per-edge models

Both edge models conform to official 223P. Worker Pi 1's six BACnet File objects now read `file-size`, the same property the Niagara edge reports. Earlier exports polled `present-value`, which File objects do not have, and that disagreement was one cause of the union failing.

The 65 pySHACL violations on Worker Pi 2 are 30 `hasQuantityKind` and 30 `hasUnit` closed-world QUDT checks plus 5 QUDT unit dimension-vector checks. Shifty does not report them with the same closure, so they come from how the two engines load QUDT, not from the model.

### Central aggregate

The union is expected to fail until the two edges agree on every property. The 99 Shifty violations are:

- **90** results on 44 properties typed both `ActuatableProperty` (Niagara proxies of writable points) and `ObservableProperty` (BACpypes3 read-only view) for the same `bacnet://` reference.
- **9** `EnumerableProperty` nodes that end up with two `EnumerationKind` values, one from each edge.

The collector keeps both sides and drops neither, so the disagreement stays visible to anyone querying the data lake. Reconcile still pairs every shared FEC reference: 65 refs appear in both edges ([compare_edges.py](../sparql/compare_edges.py)).

## Counts

| Graph | Triples |
| --- | ---: |
| `urn:central:graph:bench:worker-pi-1-bacnet` | 1,760 |
| `urn:central:graph:bench:worker-pi-2-niagara` | 1,895 |
| Data union (shared triples collapse) | 2,209 |
| Union with 6 provenance triples ([central-aggregated.ttl](central-aggregated.ttl)) | 2,215 |

[central-aggregated.trig](central-aggregated.trig) is the same dataset with one named graph per edge.