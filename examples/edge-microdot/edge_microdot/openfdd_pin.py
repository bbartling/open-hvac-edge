"""Startup note for the Open-FDD pin. Rules run only after the tag is vendored."""
from __future__ import annotations

from pathlib import Path

from edge_microdot.openfdd_roles import ROLES_PATH, roles_sha256, verify_roles_pin

ROOT = Path(__file__).resolve().parents[1]
VERSION_FILE = ROOT / "OPENFDD_VERSION"
VENDOR = ROOT / "vendor" / "open-fdd"


def pinned_version() -> str:
    return VERSION_FILE.read_text(encoding="utf-8").strip()


def rules_zip() -> Path:
    return VENDOR / f"open-fdd-rules-{pinned_version()}.zip"


def roles_file() -> Path:
    return ROLES_PATH


def startup_lines() -> list[str]:
    version = pinned_version()
    lines: list[str] = []
    archive = rules_zip()
    if archive.is_file():
        lines.append(f"Open-FDD {version} rules archive: {archive.name}")
    else:
        lines.append(
            f"Open-FDD {version} is not vendored.",
        )
        lines.append("No pinned rules are loaded. Run scripts/fetch_openfdd.py after the tag is published.")
    if roles_file().is_file():
        try:
            verify_roles_pin()
        except RuntimeError as exc:
            lines.append(f"Roles pin mismatch: {exc}")
        else:
            lines.append(f"Open-FDD roles: {roles_file().name} sha256={roles_sha256()[:12]}…")
    else:
        lines.append("Open-FDD roles file is missing under vendor/open-fdd/roles/")
    return lines