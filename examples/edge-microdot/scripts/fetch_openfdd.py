"""Download pinned Open-FDD release assets. No network at runtime."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION_FILE = ROOT / "OPENFDD_VERSION"
VENDOR = ROOT / "vendor" / "open-fdd"
ROLES_DIR = VENDOR / "roles"
REPO = "bbartling/open-fdd"
ASSETS = ("open-fdd-rules-{version}.zip", "open-fdd-ui-{version}.zip")


def version() -> str:
    return VERSION_FILE.read_text(encoding="utf-8").strip()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=60) as response:
        dest.write_bytes(response.read())


def _extract_roles(rules_zip: Path) -> Path:
    ROLES_DIR.mkdir(parents=True, exist_ok=True)
    dest = ROLES_DIR / "openfdd-roles.json"
    with zipfile.ZipFile(rules_zip) as zf:
        for name in zf.namelist():
            if name.endswith("openfdd-roles.json") and "roles/" in name.replace("\\", "/"):
                dest.write_bytes(zf.read(name))
                break
        else:
            raise SystemExit(f"openfdd-roles.json not found inside {rules_zip.name}")
    sha_path = dest.with_suffix(dest.suffix + ".sha256")
    digest = _sha256(dest)
    sha_path.write_text(f"{digest}  {dest.name}\n", encoding="utf-8")
    return dest


def _write_pin(artifacts: dict[str, str]) -> None:
    pin = {
        "openfdd_release": version(),
        "artifacts": artifacts,
    }
    if (VENDOR / "PIN.json").is_file():
        prev = json.loads((VENDOR / "PIN.json").read_text(encoding="utf-8"))
        for key in ("openfdd_tag_sha", "roles_version"):
            if key in prev:
                pin[key] = prev[key]
    (VENDOR / "PIN.json").write_text(json.dumps(pin, indent=1) + "\n", encoding="utf-8")


def fetch(*, require: bool) -> int:
    ver = version()
    artifacts: dict[str, str] = {}
    missing: list[str] = []
    for name in ASSETS:
        filename = name.format(version=ver)
        base = f"https://github.com/{REPO}/releases/download/v{ver}/{filename}"
        zip_path = VENDOR / filename
        try:
            _download(base, zip_path)
            _download(base + ".sha256", VENDOR / (filename + ".sha256"))
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                missing.append(filename)
                continue
            raise
        expected = (VENDOR / (filename + ".sha256")).read_text(encoding="utf-8").split()[0]
        got = _sha256(zip_path)
        if got != expected:
            raise SystemExit(f"{filename} sha256 {got} != {expected}")
        artifacts[filename] = got
        print(f"vendored {filename}")
        if filename.startswith("open-fdd-rules-"):
            roles_path = _extract_roles(zip_path)
            artifacts["roles/openfdd-roles.json"] = _sha256(roles_path)
            print(f"extracted roles/{roles_path.name}")
    if missing:
        message = f"Open-FDD v{ver} has no release asset yet: {', '.join(missing)}"
        if require:
            raise SystemExit(message)
        print(message)
    elif artifacts:
        _write_pin(artifacts)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require", action="store_true", help="Fail if the tag is not published")
    args = parser.parse_args(argv)
    return fetch(require=args.require)


if __name__ == "__main__":
    raise SystemExit(main())