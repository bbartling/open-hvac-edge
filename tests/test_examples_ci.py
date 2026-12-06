"""CI smoke for examples/models, sparql/, and fdd/."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from rdflib import Graph

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "examples" / "models"
SPARQL = ROOT / "examples" / "sparql"
FDD = ROOT / "examples" / "fdd"


@pytest.mark.parametrize(
    "ttl",
    [
        MODELS / "worker-pi-1-bacpypes3.ttl",
        MODELS / "worker-pi-2-niagara.ttl",
        MODELS / "central-aggregated.ttl",
        ROOT / "examples" / "bench-scan.ttl",
    ],
)
def test_example_ttl_parses(ttl: Path):
    graph = Graph()
    graph.parse(ttl, format="turtle")
    assert len(graph) > 50


def test_sparql_equipment_counts():
    graph = Graph()
    graph.parse(MODELS / "worker-pi-1-bacpypes3.ttl", format="turtle")
    q = (SPARQL / "queries" / "01_points_by_equipment.rq").read_text(encoding="utf-8")
    rows = {(str(r[0]), int(r[1])) for r in graph.query(q)}
    assert ("https://example.org/bench/equip/device-5007", 65) in rows


def test_sparql_compare_edges():
    proc = subprocess.run(
        [sys.executable, str(SPARQL / "compare_edges.py")],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "shared_fec_refs=65" in proc.stdout


def test_sparql_provenance():
    graph = Graph()
    graph.parse(MODELS / "central-aggregated.ttl", format="turtle")
    q = (SPARQL / "queries" / "04_edge_provenance.rq").read_text(encoding="utf-8")
    edges = {str(row[1]) for row in graph.query(q)}
    assert edges == {"worker-pi-1-bacnet", "worker-pi-2-niagara"}


@pytest.mark.skipif(
    __import__("importlib").util.find_spec("duckdb") is None,
    reason="duckdb not installed",
)
def test_fdd_sensor_sweep_runs():
    proc = subprocess.run(
        [sys.executable, str(FDD / "run_sensor_sweep.py")],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "sv_range.sql" in proc.stdout
    assert "fault_rules=" in proc.stdout


def test_trig_named_graph_per_edge():
    proc = subprocess.run(
        [sys.executable, str(SPARQL / "run_query.py"), "--data", str(MODELS / "central-aggregated.trig"),
         "--sparql", str(SPARQL / "queries" / "05_points_per_edge_graph.rq")],
        check=True, capture_output=True, text=True,
    )
    rows = [line.split("\t") for line in proc.stdout.splitlines() if line.strip()]
    assert {r[0] for r in rows} == {
        "urn:central:graph:bench:worker-pi-1-bacnet",
        "urn:central:graph:bench:worker-pi-2-niagara",
    }


def test_shared_refs_carry_niagara_units():
    proc = subprocess.run(
        [sys.executable, str(SPARQL / "run_query.py"), "--data", str(MODELS / "central-aggregated.trig"),
         "--sparql", str(SPARQL / "queries" / "06_shared_refs_with_niagara_units.rq")],
        check=True, capture_output=True, text=True,
    )
    rows = [line.split("\t") for line in proc.stdout.splitlines() if line.strip()]
    assert rows and all(r[1].startswith("http://qudt.org/vocab/unit/") for r in rows)


def test_pi1_file_objects_read_file_size():
    graph = Graph()
    graph.parse(MODELS / "worker-pi-1-bacpypes3.ttl", format="turtle")
    q = """
    PREFIX bacnet: <http://data.ashrae.org/bacnet/2020#>
    SELECT ?pid WHERE { ?r bacnet:object-type "file" ; bacnet:property-identifier ?pid . }
    """
    pids = {str(row[0]) for row in graph.query(q)}
    assert pids == {"file-size"}


@pytest.mark.skipif(
    __import__("importlib").util.find_spec("duckdb") is None,
    reason="duckdb not installed",
)
def test_fdd_sweep_on_fec_sample():
    proc = subprocess.run(
        [sys.executable, str(FDD / "run_sensor_sweep.py"), "--parquet", str(FDD / "data" / "fec-sample"), "--replay"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "series=6" in proc.stdout
    assert "sv_stale.sql\tassessed=6\tfaulted=0" in proc.stdout


@pytest.mark.skipif(
    __import__("importlib").util.find_spec("duckdb") is None,
    reason="duckdb not installed",
)
def test_fdd_synthetic_in_range_is_clean():
    proc = subprocess.run([sys.executable, str(FDD / "run_sensor_sweep.py")], check=True, capture_output=True, text=True)
    assert "fault_rules=none" in proc.stdout