"""Haystack tag binding against openfdd-roles.json haystack specs."""
from __future__ import annotations

import re
from typing import Any

from edge_microdot.openfdd_roles import load_roles, resolve_role, roles_by_name

_FUNCTION = frozenset({"sensor", "sp", "cmd"})
_TOKEN = re.compile(r"[^a-z0-9]+")


def _split_tags(raw: Any) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, (list, tuple, set)):
        parts = [str(x).strip() for x in raw if str(x).strip()]
    else:
        text = str(raw).strip()
        if not text:
            return []
        parts = re.split(r"[,;\s]+", text)
    out: list[str] = []
    for part in parts:
        for token in _TOKEN.split(part.lower()):
            if token:
                out.append(token)
    return out


def _marker_set(target: Any) -> set[str]:
    extra = getattr(target, "extra", None) or {}
    if not isinstance(extra, dict):
        extra = {}
    tags = _split_tags(extra.get("haystack_tags") or extra.get("tags"))
    tags.extend(_split_tags(extra.get("markers")))
    label = getattr(target, "label", None)
    if label and not tags:
        tags = _split_tags(label)
    return set(tags)


def _function_marker(tags: set[str]) -> str | None:
    found = [m for m in _FUNCTION if m in tags]
    if len(found) != 1:
        return None
    return found[0]


def _equip_markers(target: Any) -> set[str]:
    extra = getattr(target, "extra", None) or {}
    if not isinstance(extra, dict):
        return set()
    raw = extra.get("equip_markers") or extra.get("equipment_markers") or extra.get("equipment_tags")
    return set(_split_tags(raw))


def _point_class(target: Any) -> str:
    extra = getattr(target, "extra", None) or {}
    if not isinstance(extra, dict):
        return ""
    for key in ("haystack_class", "nf_class", "class"):
        val = extra.get(key)
        if val:
            return str(val).strip()
    cls = extra.get("class_223p") or extra.get("s223_class") or ""
    if not cls:
        return ""
    if cls.startswith("s223:"):
        local = cls[len("s223:") :]
        return re.sub(r"([a-z])([A-Z])", r"\1-\2", local).lower()
    return cls.lower()


def _markers_match(point_tags: set[str], required: list[str], custom: list[str] | None) -> bool:
    need = set(required) | set(custom or [])
    if not need:
        return False
    return need <= point_tags


def _alt_markers_match(point_tags: set[str], alt: list[list[str]] | None, custom: list[str] | None) -> bool:
    if not alt:
        return False
    for group in alt:
        if _markers_match(point_tags, group, custom):
            return True
    return False


def role_score_point(tags: set[str], cls: str, role_def: dict[str, Any], *, equip_tags: set[str]) -> int:
    """Return 0 if the point does not bind, 1 marker match, 2 class match."""
    hs = role_def.get("haystack") or {}
    if hs.get("binding_scope") == "derived":
        return 0
    if hs.get("binding_scope") == "weather" and "weather" not in tags:
        return 0
    forbid = set(hs.get("forbid") or [])
    if forbid & tags:
        return 0
    equip_forbid = set(hs.get("equip_forbid") or [])
    if equip_forbid & equip_tags:
        return 0
    equip_need = set(hs.get("equip_markers") or [])
    if equip_need and not (equip_need <= equip_tags):
        return 0
    role_markers = list(hs.get("markers") or [])
    fn_in_role = [m for m in _FUNCTION if m in role_markers]
    fn_on_point = _function_marker(tags)
    if fn_in_role:
        if fn_on_point is None or fn_on_point not in fn_in_role:
            return 0
        for other in _FUNCTION:
            if other not in fn_in_role and other in tags:
                return 0
    else:
        if fn_on_point in _FUNCTION:
            return 0
    classes = [str(c).strip().lower() for c in (hs.get("classes") or [])]
    if cls and classes and cls.lower() in classes:
        return 2
    custom = list(hs.get("custom_markers") or [])
    if _markers_match(tags, role_markers, custom):
        return 1
    if _alt_markers_match(tags, hs.get("alt_markers"), custom):
        return 1
    return 0


def candidates_for_target(target: Any) -> list[tuple[str, int]]:
    tags = _marker_set(target)
    cls = _point_class(target)
    equip_tags = _equip_markers(target)
    scored: list[tuple[str, int]] = []
    for name, row in roles_by_name().items():
        hs = row.get("haystack")
        if not hs:
            continue
        score = role_score_point(tags, cls, row, equip_tags=equip_tags)
        if score > 0:
            scored.append((name, score))
    return scored


def _optional_hits(tags: set[str], role_def: dict[str, Any]) -> int:
    optional = (role_def.get("haystack") or {}).get("optional") or []
    return sum(1 for m in optional if m in tags)


def _marker_list(role_def: dict[str, Any]) -> set[str]:
    hs = role_def.get("haystack") or {}
    out = set(hs.get("markers") or [])
    out.update(hs.get("custom_markers") or [])
    return out


def _pick_role(candidates: list[tuple[str, int]], tags: set[str]) -> str | None:
    if not candidates:
        return None
    best_score = max(score for _, score in candidates)
    top = [(name, score) for name, score in candidates if score == best_score]
    if len(top) == 1:
        return top[0][0]
    # Optional markers tie-break (more optional wins)
    opt_ranked = sorted(
        top,
        key=lambda item: (
            -_optional_hits(tags, roles_by_name()[item[0]]),
            item[0],
        ),
    )
    if len(opt_ranked) >= 2 and _optional_hits(tags, roles_by_name()[opt_ranked[0][0]]) != _optional_hits(
        tags, roles_by_name()[opt_ranked[1][0]]
    ):
        return opt_ranked[0][0]
    # Strict superset of markers wins
    sets = {name: _marker_list(roles_by_name()[name]) for name, _ in top}
    for i, (name_a, _) in enumerate(top):
        superset = True
        for j, (name_b, _) in enumerate(top):
            if i == j:
                continue
            if not (sets[name_a] > sets[name_b]):
                superset = False
                break
        if superset and any(sets[name_a] > sets[name_b] for name_b, _ in top if name_b != name_a):
            return name_a
    return None


def bind_target(target: Any) -> str | None:
    extra = getattr(target, "extra", None) or {}
    if isinstance(extra, dict):
        explicit = extra.get("role") or extra.get("input_term")
        if explicit:
            resolved = resolve_role(str(explicit))
            if resolved in roles_by_name():
                return resolved
    tags = _marker_set(target)
    if not tags:
        return None
    candidates = candidates_for_target(target)
    return _pick_role(candidates, tags)