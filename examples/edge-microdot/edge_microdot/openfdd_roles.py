"""Canonical roles from vendor/open-fdd/roles/openfdd-roles.json (Open-FDD 5.0.22)."""
from __future__ import annotations

import hashlib
import json
import warnings
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "vendor" / "open-fdd"
ROLES_PATH = VENDOR / "roles" / "openfdd-roles.json"
ROLES_SHA_PATH = ROLES_PATH.with_suffix(ROLES_PATH.suffix + ".sha256")
PIN_PATH = VENDOR / "PIN.json"

PERCENT_PARAMETER_KEYS = frozenset({
    "valve_open_pct", "valve_open", "valve_shut", "econ1_damper_max", "econ2_damper",
    "clg_open_min", "econ3_damper_hi", "htg_open_min", "econ6_damper_max", "econ7_damper_min",
    "eps_vfd_spd", "clg_on_min", "econ_full_open", "econ_min_pos", "clg_full_min",
    "oa_damper_econ_low", "clg_inactive_max", "htg_on_min", "htg_full_min", "damper_low",
    "command_min", "position_error", "mode_valve_min", "null_fraction", "min_oa_frac",
    "reset_slope", "always_on_pct", "eps_airflow", "reheat_pct", "full_open_pct",
    "damper_closed_max", "reheat_cmd",
})
CORE_VERSION = 5


@lru_cache(maxsize=1)
def load_roles() -> dict[str, Any]:
    return json.loads(ROLES_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def roles_by_name() -> dict[str, dict[str, Any]]:
    return {row["role"]: row for row in load_roles()["roles"]}


def rule_input_names() -> list[str]:
    return sorted(name for name, row in roles_by_name().items() if row.get("rule_input"))


def wire_unit(row: Mapping[str, Any]) -> str | None:
    unit = row.get("unit")
    if not unit:
        return None
    return str(unit).split(":", 1)[-1]


def ingest_conversions() -> list[dict[str, Any]]:
    return list(load_roles().get("ingest_conversions") or [])


@lru_cache(maxsize=1)
def _name_index() -> tuple[dict[str, str], frozenset[str]]:
    doc = load_roles()
    ambiguous = frozenset(doc.get("ambiguous_legacy_names") or {})
    out: dict[str, str] = {}
    for row in doc["roles"]:
        role = row["role"]
        for key in list(row.get("legacy_keys") or []) + list(row.get("aliases") or []):
            if key in ambiguous or key == role:
                continue
            out[key] = role
    return out, ambiguous


def legacy_to_role() -> dict[str, str]:
    return dict(_name_index()[0])


def ambiguous_legacy_names() -> frozenset[str]:
    return _name_index()[1]


def resolve_role(name: str, *, warn: bool = False) -> str:
    if not name:
        return name
    if name in roles_by_name():
        return name
    mapped = _name_index()[0].get(name)
    if mapped is None:
        return name
    if warn:
        warnings.warn(
            f"role name {name!r} is a legacy key; use {mapped!r} (removed in 6.0)",
            DeprecationWarning,
            stacklevel=2,
        )
    return mapped


_PERCENT_ROLES: frozenset[str] | None = None


def percent_roles() -> frozenset[str]:
    global _PERCENT_ROLES
    if _PERCENT_ROLES is None:
        _PERCENT_ROLES = frozenset(
            name for name, row in roles_by_name().items() if wire_unit(row) == "PERCENT"
        )
    return _PERCENT_ROLES


def _scale_parameters(parameters: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in parameters.items():
        if key in PERCENT_PARAMETER_KEYS and isinstance(value, (int, float)) and not isinstance(value, bool):
            out[key] = value * 100.0
        else:
            out[key] = value
    roles = out.get("roles")
    if isinstance(roles, dict):
        out["roles"] = {resolve_role(str(role)): spec for role, spec in roles.items()}
    sensors = out.get("sensors")
    if isinstance(sensors, dict):
        renamed_sensors: dict[str, Any] = {}
        for series, spec in sensors.items():
            if isinstance(spec, dict) and "role" in spec:
                spec = {**spec, "role": resolve_role(str(spec["role"]))}
            renamed_sensors[series] = spec
        out["sensors"] = renamed_sensors
    return out


def migrate_saved(
    points: list[dict],
    configs: list[dict],
    version: int,
) -> tuple[list[dict], list[dict], int, bool]:
    if version >= CORE_VERSION:
        return points, configs, version, False
    percent = percent_roles()
    new_points = []
    for point in points:
        role = resolve_role(str(point.get("role") or ""))
        updated = {**point, "role": role or point.get("role")}
        scale = updated.get("si_scale", 1)
        if role in percent and isinstance(scale, (int, float)) and not isinstance(scale, bool):
            if abs(scale - 1.0) < 1e-12:
                updated["si_scale"] = 100.0
            elif abs(scale - 0.01) < 1e-12:
                updated["si_scale"] = 1.0
        new_points.append(updated)
    new_configs = []
    for config in configs:
        parameters = config.get("parameters") or {}
        if not isinstance(parameters, dict):
            new_configs.append(config)
            continue
        new_configs.append({**config, "parameters": _scale_parameters(parameters)})
    return new_points, new_configs, CORE_VERSION, True


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def roles_sha256() -> str:
    return _file_sha256(ROLES_PATH)


def verify_roles_pin() -> None:
    if not PIN_PATH.is_file():
        return
    pin = json.loads(PIN_PATH.read_text(encoding="utf-8"))
    expected = (pin.get("artifacts") or {}).get("roles/openfdd-roles.json")
    if not expected:
        return
    got = roles_sha256()
    if ROLES_SHA_PATH.is_file():
        listed = ROLES_SHA_PATH.read_text(encoding="utf-8").strip().split()[0]
        if got != listed:
            raise RuntimeError(f"roles sha256 {got} != {listed}")
    if got != expected:
        raise RuntimeError(f"roles sha256 {got} != PIN.json {expected}")