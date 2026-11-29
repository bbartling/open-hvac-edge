"""QUDT wire units for edge telemetry using ingest_conversions from openfdd-roles.json."""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Tuple

from edge_microdot.openfdd_roles import ingest_conversions, load_roles

_NORM = re.compile(r"[^a-zA-Z0-9]+")


@lru_cache(maxsize=1)
def _conversion_index() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for row in ingest_conversions():
        key = _norm_key(row.get("from") or "")
        if key:
            out[key] = row
    for qudt, row in (load_roles().get("units") or {}).items():
        hs = row.get("haystack")
        if hs:
            k = _norm_key(str(hs))
            if k and k not in out:
                out[k] = {"from": hs, "to": qudt, "multiplier": 1.0, "offset": 0.0}
    extras = {
        "c": ("unit:DEG_C", 1.0, 0.0),
        "degc": ("unit:DEG_C", 1.0, 0.0),
        "degreecelsius": ("unit:DEG_C", 1.0, 0.0),
        "pa": ("unit:PA", 1.0, 0.0),
        "pascal": ("unit:PA", 1.0, 0.0),
        "percent": ("unit:PERCENT", 1.0, 0.0),
        "pct": ("unit:PERCENT", 1.0, 0.0),
        "kwh": ("unit:KiloW-HR", 1.0, 0.0),
        "kw": ("unit:KiloW", 1.0, 0.0),
        "ls": ("unit:L-PER-SEC", 1.0, 0.0),
        "lps": ("unit:L-PER-SEC", 1.0, 0.0),
        "m3s": ("unit:L-PER-SEC", 1000.0, 0.0),
        "m3persec": ("unit:L-PER-SEC", 1000.0, 0.0),
        "inh2o": ("unit:PA", 249.0889, 0.0),
        "in_h2o": ("unit:PA", 249.0889, 0.0),
        "inwc": ("unit:PA", 249.0889, 0.0),
        "rh": ("unit:PERCENT_RH", 1.0, 0.0),
        "percentrh": ("unit:PERCENT_RH", 1.0, 0.0),
        "hz": ("unit:HZ", 1.0, 0.0),
        "byte": ("unit:BYTE", 1.0, 0.0),
        "bytes": ("unit:BYTE", 1.0, 0.0),
    }
    for key, (qudt, mult, off) in extras.items():
        if key not in out:
            out[key] = {"from": key, "to": qudt, "multiplier": mult, "offset": off}
    return out


def _norm_key(raw: str) -> str:
    return _NORM.sub("", raw.casefold())


def _wire_token(qudt: str | None) -> str:
    if not qudt:
        return ""
    text = str(qudt).strip()
    if ":" in text:
        text = text.split(":", 1)[1]
    return text


def _lookup(raw_unit: str | None) -> dict | None:
    key = _norm_key(raw_unit or "")
    if not key:
        return None
    return _conversion_index().get(key)


def to_si(value: float | None, raw_unit: str | None) -> Tuple[float | None, str]:
    conv = _lookup(raw_unit)
    if conv is None:
        token = _wire_token(raw_unit)
        if token:
            return value, token
        return value, (raw_unit or "").strip()
    mult = float(conv.get("multiplier", 1.0))
    off = float(conv.get("offset", 0.0))
    wire = _wire_token(str(conv.get("to") or ""))
    if value is None:
        return None, wire
    return value * mult + off, wire


def normalize_si_unit(raw_unit: str | None) -> str:
    return to_si(None, raw_unit)[1]