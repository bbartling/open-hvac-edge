"""Canonical Open-FDD roles from vendored openfdd-roles.json (no invented vocabulary)."""
from __future__ import annotations

from typing import Any

from edge_microdot import haystack_bind, openfdd_roles

resolve_role = openfdd_roles.resolve_role


def to_input_term(raw: str | None) -> str:
    """Map a legacy key or canonical role name; unknown free text returns ''."""
    if not raw:
        return ""
    text = str(raw).strip()
    if not text:
        return ""
    if text in openfdd_roles.roles_by_name():
        return text
    mapped = openfdd_roles.legacy_to_role().get(text) or openfdd_roles.legacy_to_role().get(text.lower())
    if mapped:
        return mapped
    resolved = resolve_role(text)
    if resolved in openfdd_roles.roles_by_name():
        return resolved
    return ""


def input_term_from_target(target: Any) -> str:
    extra = getattr(target, "extra", None) or {}
    if not isinstance(extra, dict):
        extra = {}
    for key in ("input_term", "s223_input_term"):
        term = to_input_term(extra.get(key))
        if term:
            return term
    term = to_input_term(extra.get("role"))
    if term:
        return term
    bound = haystack_bind.bind_target(target)
    return bound or ""


RETIRED_ACRONYMS: frozenset[str] = frozenset(openfdd_roles.legacy_to_role())