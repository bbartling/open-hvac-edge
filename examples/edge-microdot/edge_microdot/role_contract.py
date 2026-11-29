"""Rule-input roles and QUDT wire units from the vendored Open-FDD roles file."""
from __future__ import annotations

from edge_microdot.openfdd_roles import roles_by_name, rule_input_names, wire_unit

INPUT_NAME = r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$"


def _build_role_units() -> dict[str, str]:
    out: dict[str, str] = {}
    for name in rule_input_names():
        row = roles_by_name()[name]
        unit = wire_unit(row)
        out[name] = unit if unit is not None else ""
    return out


ROLE_UNITS: dict[str, str] = _build_role_units()