#!/usr/bin/env python3
"""Validate the Anicca Aside extension and build the Chrome Web Store zip.

Usage:
    python3 store/build_store_zip.py --check       # validate only, no writes
    python3 store/build_store_zip.py               # validate + build store/dist/*.zip

The zip is not committed (see store/.gitignore); it is rebuilt from source, so
the artifact always matches the manifest and icons in the tree. Deterministic:
sorted entries, fixed timestamps, fixed permissions.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # apps/anicca-aside
LICENSE = ROOT.parents[1] / "LICENSE"
STORE = ROOT / "store"
DIST = STORE / "dist"

RUNTIME_FILES = [
    "manifest.json",
    "anicca.tokens.css",
    "background.js",
    "intervention_policy.js",
    "sidepanel.html",
    "sidepanel.js",
]
ICONS = {str(size): f"icons/icon-{size}.png" for size in (16, 32, 48, 128)}
PACKAGE_FILES = sorted([LICENSE.name, *RUNTIME_FILES, *ICONS.values()])

REMOTE_CODE_PATTERNS = [
    (re.compile(r"""(?:src|href)\s*=\s*["']https?://"""), "remote <script>/<link> reference"),
    (re.compile(r"\b(?:fetch|sendBeacon|XMLHttpRequest|WebSocket|EventSource)\s*\("), "network request API"),
    (re.compile(r"""\bimport\s*\(\s*["']https?://"""), "dynamic import of a remote module"),
    (re.compile(r"""(?:XMLHttpRequest|WebSocket)\s*\(\s*["']wss?://|https?://"""), "network object to a remote URL"),
    (re.compile(r"""\beval\s*\("""), "eval() (disallowed by MV3 CSP)"),
    (re.compile(r"""\bnew\s+Function\s*\("""), "new Function() (disallowed by MV3 CSP)"),
    (re.compile(r"""(?:unpkg|jsdelivr|cdnjs|googleapis|gstatic)\.(?:com|net)"""), "remote CDN host"),
]


def png_size(path: Path):
    data = path.read_bytes()[:24]
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", data[16:24])


def validate():
    errors: list[str] = []
    if LICENSE.is_symlink() or not LICENSE.is_file() or not LICENSE.read_bytes().strip():
        errors.append("missing, linked or blank repository LICENSE")

    manifest_path = ROOT / "manifest.json"
    manifest = json.loads(manifest_path.read_text())

    if manifest.get("manifest_version") != 3:
        errors.append(f"manifest_version is {manifest.get('manifest_version')!r}, expected 3")

    version = str(manifest.get("version", ""))
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        errors.append(f"version {version!r} is not x.y.z")
    pkg = json.loads((ROOT / "package.json").read_text())
    if pkg.get("version") != version:
        errors.append(f"package.json version {pkg.get('version')!r} != manifest {version!r}")

    if manifest.get("icons") != ICONS or manifest.get("action", {}).get("default_icon") != ICONS:
        errors.append("manifest and action icons must match the packaged PNGs")
    for size, rel in ICONS.items():
        path = ROOT / rel
        if not path.is_file() or path.is_symlink():
            errors.append(f"missing or linked icon: {rel}")
            continue
        dims = png_size(path)
        if dims is None:
            errors.append(f"icon {rel} is not a PNG")
        elif dims != (int(size), int(size)):
            errors.append(f"icon {rel} is {dims[0]}x{dims[1]}, declared {size}")

    for name in RUNTIME_FILES:
        path = ROOT / name
        if not path.is_file() or path.is_symlink():
            errors.append(f"missing or linked runtime file: {name}")
            continue
        text = path.read_text(encoding="utf-8")
        for pattern, label in REMOTE_CODE_PATTERNS:
            if pattern.search(text):
                errors.append(f"{path.relative_to(ROOT)}: {label}")

    if manifest.get("permissions") != ["sidePanel"] or manifest.get("incognito") != "not_allowed":
        errors.append("expected only sidePanel permission and disabled incognito access")
    for key in ("host_permissions", "optional_permissions", "optional_host_permissions", "content_scripts"):
        if manifest.get(key):
            errors.append(f"unexpected {key}")
    csp = json.dumps(manifest.get("content_security_policy") or {})
    if "unsafe-eval" in csp or "http://" in csp or "https://" in csp:
        errors.append(f"unsafe content_security_policy: {csp}")

    return manifest, errors


def build(manifest) -> tuple[Path, str]:
    DIST.mkdir(parents=True, exist_ok=True)
    out = DIST / f"anicca-aside-{manifest['version']}.zip"
    with tempfile.NamedTemporaryFile(delete=False, dir=DIST, suffix=".zip") as tmp:
        tmp_path = Path(tmp.name)
    try:
        with zipfile.ZipFile(tmp_path, "w") as zf:
            for name in PACKAGE_FILES:
                info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o644 << 16
                source = LICENSE if name == LICENSE.name else ROOT / name
                zf.writestr(info, source.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
        tmp_path.replace(out)
    finally:
        tmp_path.unlink(missing_ok=True)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    (DIST / f"{out.name}.sha256").write_text(f"{digest}  {out.name}\n")
    return out, digest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="validate only")
    args = ap.parse_args()
    manifest, errors = validate()
    if errors:
        for e in errors:
            print(f"FAIL {e}")
        print(f"RESULT invalid errors={len(errors)}")
        return 1
    print(f"OK manifest_version=3 version={manifest['version']} files={len(PACKAGE_FILES)}")
    print("OK icons " + ", ".join(sorted(manifest["icons"])))
    print("OK static checks passed, permissions=" + ",".join(manifest.get("permissions", [])))
    if args.check:
        print("RESULT valid (check only, no zip written)")
        return 0
    out, digest = build(manifest)
    with zipfile.ZipFile(out) as zf:
        names = zf.namelist()
    print(f"WROTE {out} bytes={out.stat().st_size} entries={len(names)}")
    print(f"SHA256 {digest}")
    print("RESULT built " + out.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
