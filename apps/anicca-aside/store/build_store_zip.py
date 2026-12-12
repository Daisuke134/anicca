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
STORE = ROOT / "store"
DIST = STORE / "dist"

RUNTIME_FILES = [
    "manifest.json",
    "background.js",
    "intervention_policy.js",
    "sidepanel.html",
    "sidepanel.js",
]
RUNTIME_GLOBS = ["icons/*.png"]
REQUIRED_ICON_SIZES = (16, 48, 128)
ALLOWED_ICON_SIZES = (16, 32, 48, 128)

REMOTE_CODE_PATTERNS = [
    (re.compile(r"""(?:src|href)\s*=\s*["']https?://"""), "remote <script>/<link> reference"),
    (re.compile(r"""\bfetch\s*\(\s*["']https?://"""), "fetch() to a remote URL"),
    (re.compile(r"""\bimport\s*\(\s*["']https?://"""), "dynamic import of a remote module"),
    (re.compile(r"""(?:XMLHttpRequest|WebSocket)\s*\(\s*["']wss?://|https?://"""), "network object to a remote URL"),
    (re.compile(r"""\beval\s*\("""), "eval() (disallowed by MV3 CSP)"),
    (re.compile(r"""\bnew\s+Function\s*\("""), "new Function() (disallowed by MV3 CSP)"),
    (re.compile(r"""(?:unpkg|jsdelivr|cdnjs|googleapis|gstatic)\.(?:com|net)"""), "remote CDN host"),
]


def fail(errors, message):
    errors.append(message)


def png_size(path: Path):
    data = path.read_bytes()[:24]
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", data[16:24])


def iter_source_files():
    for name in RUNTIME_FILES:
        path = ROOT / name
        if path.exists():
            yield path
    for pattern in RUNTIME_GLOBS:
        yield from sorted(ROOT.glob(pattern))


def validate():
    errors: list[str] = []
    manifest_path = ROOT / "manifest.json"
    manifest = json.loads(manifest_path.read_text())

    if manifest.get("manifest_version") != 3:
        fail(errors, f"manifest_version is {manifest.get('manifest_version')!r}, expected 3")

    version = str(manifest.get("version", ""))
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        fail(errors, f"version {version!r} is not x.y.z")
    pkg = json.loads((ROOT / "package.json").read_text())
    if pkg.get("version") != version:
        fail(errors, f"package.json version {pkg.get('version')!r} != manifest {version!r}")

    icons = manifest.get("icons") or {}
    default_icon = (manifest.get("action") or {}).get("default_icon") or {}
    for size in REQUIRED_ICON_SIZES:
        if str(size) not in icons:
            fail(errors, f"manifest.icons missing {size}")
        if str(size) not in default_icon:
            fail(errors, f"action.default_icon missing {size}")
    for size in icons:
        if int(size) not in ALLOWED_ICON_SIZES:
            fail(errors, f"unexpected icon size {size}")
        rel = icons[size]
        path = ROOT / rel
        if not path.exists():
            fail(errors, f"icon {rel} declared but missing")
            continue
        dims = png_size(path)
        if dims is None:
            fail(errors, f"icon {rel} is not a PNG")
        elif dims != (int(size), int(size)):
            fail(errors, f"icon {rel} is {dims[0]}x{dims[1]}, declared {size}")

    for path in iter_source_files():
        text = path.read_text(errors="ignore")
        for pattern, label in REMOTE_CODE_PATTERNS:
            if pattern.search(text):
                fail(errors, f"{path.relative_to(ROOT)}: {label}")

    permissions = set(manifest.get("permissions") or [])
    extra = permissions - {"sidePanel"}
    if extra:
        fail(errors, f"unexpected permissions added: {sorted(extra)}")
    for perm in ("tabs", "history", "cookies", "<all_urls>"):
        if perm in permissions or perm in (manifest.get("host_permissions") or []):
            fail(errors, f"over-broad permission present: {perm}")
    if manifest.get("content_scripts"):
        fail(errors, "content_scripts would read page content; the listing says it does not")
    csp = json.dumps(manifest.get("content_security_policy") or {})
    if "unsafe-eval" in csp or "http://" in csp or "https://" in csp:
        fail(errors, f"unsafe content_security_policy: {csp}")

    if not (ROOT / "sidepanel.html").exists():
        fail(errors, "sidepanel.html missing")
    return manifest, errors


def build(manifest) -> tuple[Path, str]:
    DIST.mkdir(parents=True, exist_ok=True)
    out = DIST / f"anicca-aside-{manifest['version']}.zip"
    entries: list[tuple[str, Path]] = []
    for name in RUNTIME_FILES:
        entries.append((name, ROOT / name))
    for pattern in RUNTIME_GLOBS:
        for path in sorted(ROOT.glob(pattern)):
            entries.append((str(path.relative_to(ROOT)), path))
    with tempfile.NamedTemporaryFile(delete=False, dir=DIST, suffix=".zip") as tmp:
        tmp_path = Path(tmp.name)
    with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for arcname, path in sorted(entries):
            info = zipfile.ZipInfo(arcname, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, path.read_bytes())
    tmp_path.replace(out)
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
    files = [str(p.relative_to(ROOT)) for p in iter_source_files()]
    print(f"OK manifest_version=3 version={manifest['version']} files={len(files)}")
    print("OK icons " + ", ".join(sorted(manifest["icons"])))
    print("OK no remote code, no eval, permissions=" + ",".join(manifest.get("permissions", [])))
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
