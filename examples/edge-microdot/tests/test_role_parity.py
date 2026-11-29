"""Drift checks: vendored roles pin, contract alignment, Haystack binding."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from edge_microdot import haystack_bind
from edge_microdot.history_store import HistoryStore
from edge_microdot.models import PointTarget
from edge_microdot.openfdd_roles import (
    ROLES_PATH,
    legacy_to_role,
    load_roles,
    roles_by_name,
    rule_input_names,
    roles_sha256,
    verify_roles_pin,
    wire_unit,
)
from edge_microdot.role_contract import INPUT_NAME, ROLE_UNITS
from edge_microdot.role_terms import RETIRED_ACRONYMS, to_input_term
from edge_microdot.ui_api import applicability_lines
from edge_microdot.units_si import to_si

SPEC = Path(__file__).resolve().parents[1] / "contract" / "open-fdd-ui-api.yaml"
SI = {"DEG_C", "PA", "L-PER-SEC", "PERCENT", "PERCENT_RH", "PPM", "KiloW", "KiloW-HR", "A", "NUM", "HR", None}


def test_roles_pin_sha256():
    verify_roles_pin()
    pin = (Path(__file__).resolve().parents[1] / "vendor/open-fdd/PIN.json").read_text(encoding="utf-8")
    expected = re.search(r'"roles/openfdd-roles.json": "([a-f0-9]{64})"', pin)
    assert expected
    assert roles_sha256() == expected.group(1)
    assert ROLES_PATH.is_file()


def test_role_contract_matches_openapi():
    text = SPEC.read_text(encoding="utf-8")
    spec = yaml.safe_load(text)
    enum = set(spec["components"]["schemas"]["Unit"]["enum"])
    assert enum == SI
    inputs = spec["components"]["schemas"]["InputName"]["enum"]
    assert rule_input_names() == sorted(inputs)
    for name in rule_input_names():
        row = roles_by_name()[name]
        unit = wire_unit(row)
        expected = unit if unit is not None else ""
        assert ROLE_UNITS[name] == expected
        if unit:
            assert unit in enum


def test_legacy_keys_not_invented_terms():
    assert to_input_term("not_a_real_role_name_xyz") == ""
    for key, role in legacy_to_role().items():
        assert to_input_term(key) == role


def test_ingest_conversions_match_units_si():
    for row in load_roles()["ingest_conversions"]:
        raw = row["from"]
        probe = 100.0 if raw not in {"°F", "K"} else (100.0 if raw == "K" else 212.0)
        val, wire = to_si(probe, raw)
        target = str(row["to"]).split(":", 1)[-1]
        if val is not None:
            expect = probe * float(row["multiplier"]) + float(row["offset"])
            assert val == pytest_approx(expect), raw
        assert wire == target


def test_haystack_binding_fixture_roles():
    doc = load_roles()
    for row in doc["roles"]:
        hs = row.get("haystack") or {}
        if hs.get("binding_scope") in {"derived", "weather", "fed_by_air_handling_unit", "aggregate"}:
            continue
        if hs.get("equip_markers") or hs.get("equip_forbid"):
            continue
        classes = hs.get("classes") or []
        markers = list(hs.get("markers") or []) + list(hs.get("custom_markers") or [])
        if not classes and not markers:
            continue
        if not any(m in (hs.get("markers") or []) for m in ("sensor", "sp", "cmd")):
            continue
        tags = set(markers)
        fn = [m for m in ("sensor", "sp", "cmd") if m in tags]
        if not fn:
            tags.add("sensor")
        elif "sp" in fn and "sp" not in tags:
            tags.add("sp")
        elif "cmd" in fn and "cmd" not in tags:
            tags.add("cmd")
        if "weather" in (hs.get("markers") or []):
            tags.add("weather")
        equip_tags = set(hs.get("equip_markers") or [])
        cls = classes[0] if classes else ""
        score = haystack_bind.role_score_point(tags, cls, row, equip_tags=equip_tags)
        assert score > 0, row["role"]
        target = PointTarget(
            site="demo",
            device="1",
            object_id="ai,1",
            extra={
                "haystack_tags": " ".join(sorted(tags)),
                "haystack_class": cls,
                "equip_markers": " ".join(sorted(equip_tags)),
            },
        )
        bound = haystack_bind.bind_target(target)
        if bound == row["role"]:
            continue
        cands = {name for name, sc in haystack_bind.candidates_for_target(target) if sc == score}
        assert bound is None or row["role"] in cands, (row["role"], bound, cands)


def test_binding_rejects_max_flow_setpoint_and_cmd_damper():
    sp_row = roles_by_name()["discharge_air_volume_flow_rate_setpoint"]
    tags = {"discharge", "air", "flow", "max", "sp"}
    assert haystack_bind.role_score_point(tags, "", sp_row, equip_tags=set()) == 0
    cmd_damper = roles_by_name()["outdoor_air_intake_damper_position_command"]
    feedback = roles_by_name()["outdoor_air_intake_damper_position"]
    pt_tags = {"damper", "outside", "air", "cmd"}
    assert haystack_bind.role_score_point(pt_tags, "", feedback, equip_tags=set()) == 0
    assert haystack_bind.role_score_point(pt_tags, "", cmd_damper, equip_tags=set()) > 0
    unknown = PointTarget(site="s", device="1", object_id="x", extra={"haystack_tags": "random widget sensor"})
    assert haystack_bind.bind_target(unknown) is None


def test_migration_idempotent(tmp_path):
    store = HistoryStore(tmp_path / "snaps")
    store.conn.execute(
        """
        INSERT INTO fdd.point (site_id, point_key, role, unit, kind)
        VALUES ('demo', 'p1', 'sat', 'degC', 'numeric')
        """
    )
    store.conn.execute(
        """
        INSERT INTO fdd.sample_store (site_id, point_key, ts, value)
        VALUES ('demo', 'p1', '2020-01-01T00:00:00Z', 20.0)
        """
    )
    store._set_meta_version(0)
    store._migrate_history_roles_units()
    role = store.conn.execute("SELECT role, unit FROM fdd.point").fetchone()
    assert role[0] == "discharge_air_temperature"
    assert role[1] == "DEG_C"
    v1 = store._meta_version()
    store._migrate_history_roles_units()
    assert store._meta_version() == v1 == 5
    store.close()


def test_applicability_skips_a_rule_whose_role_is_missing():
    rules = [
        {
            "rule_id": "FC1",
            "required": ["outdoor_air_intake_temperature", "mixed_air_temperature"],
        }
    ]
    lines = applicability_lines({"outdoor_air_intake_temperature"}, rules)
    assert lines == ["FC1 skipped: missing mixed_air_temperature"]


def test_retired_acronyms_frozen():
    assert "sat" in RETIRED_ACRONYMS
    assert re.fullmatch(INPUT_NAME, "discharge_air_temperature")


def pytest_approx(val, **kwargs):
    import pytest

    return pytest.approx(val, **kwargs)