"""R-20 release-readiness gate for the open Manager release.

Checks, without publishing anything, whether the planned public release
(MIT weights, ManagerBench v2, AniccaWorld, open dashboard, paper) is complete
and lawfully licensed, following two published practices:

* Model Openness Framework (MOF, arXiv 2403.13784): every released component is
  listed with its own license in one manifest (``mof.json``); Class III needs
  architecture, final weights, technical report, evaluation results, model card
  and data card; code must be OSI-approved, weights and eval data under permissive
  data licenses, documents under open content licenses.
* Hugging Face model release checklist: model card YAML metadata
  (license, pipeline_tag, library_name, language, base_model, datasets),
  limitations and evaluation sections, safetensors instead of pickle.

It also refuses to call the release ready before R-19 (sealed L4 ManagerBench)
passes in ``roadmap-status.json``. READY only means "ready for the publish step";
publishing is a public post and stays a separate, confirmed step.

CLI: ``python3 -m models.manager.release.release_gate`` prints the JSON report;
``--strict`` exits 2 when blocked.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
DEFAULT_MANIFEST = HERE / "mof.json"
DEFAULT_MODEL_CARD = HERE / "MODEL_CARD.md"
DEFAULT_STATUS = REPO_ROOT / "docs/superpowers/specs/roadmap-status.json"

# MOF component requirements per class (cumulative: II includes III, I includes II).
CLASS_REQUIREMENTS: dict[str, tuple[str, ...]] = {
    "III": (
        "model_architecture",
        "model_parameters_final",
        "technical_report",
        "evaluation_results",
        "model_card",
        "data_card",
    ),
    "II": (
        "training_code",
        "inference_code",
        "evaluation_code",
        "evaluation_data",
        "supporting_libraries",
    ),
    "I": (
        "research_paper",
        "training_datasets",
        "data_preprocessing_code",
        "model_parameters_intermediate",
    ),
}
CLASS_ORDER = ("III", "II", "I")

OSI_APPROVED = {
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "MPL-2.0", "ISC",
    "GPL-2.0-only", "GPL-3.0-only", "LGPL-3.0-only", "AGPL-3.0-only",
}
PERMISSIVE_DATA = {"CDLA-Permissive-2.0", "CC-BY-4.0", "CC0-1.0", "MIT", "Apache-2.0"}
OPEN_CONTENT = {"CC-BY-4.0", "CC0-1.0", "CC-BY-SA-4.0", "MIT", "Apache-2.0"}
ACCEPTABLE_BY_CATEGORY: dict[str, set[str] | None] = {
    "code": OSI_APPROVED,
    "weights": PERMISSIVE_DATA,
    "eval_data": PERMISSIVE_DATA,
    "docs": OPEN_CONTENT,
    "data": None,  # MOF accepts any dataset license; upstream checks below still apply.
}
# Upstreams whose terms allow redistributing derived MIT/permissive weights or data.
PERMISSIVE_UPSTREAM = {
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "CC-BY-4.0", "CC0-1.0",
    "CDLA-Permissive-2.0", "ISC",
}
WEIGHT_FORMATS_OK = {"safetensors", "gguf"}
REQUIRED_CARD_METADATA = ("license", "pipeline_tag", "library_name", "language", "base_model", "datasets")
REQUIRED_CARD_SECTIONS = ("intended use", "limitations", "evaluation")
DEPENDENCIES = ("R-19",)


def load_manifest(path: Path = DEFAULT_MANIFEST) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _scalar(v: str) -> Any:
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        return [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
    return v.strip("'\"")


def parse_model_card(text: str) -> tuple[dict[str, Any], set[str]]:
    """Return (YAML front-matter metadata, lower-cased ## section titles)."""
    meta: dict[str, Any] = {}
    body = text
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if m:
        front, body = m.group(1), m.group(2)
        key = None
        for line in front.splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            item = re.match(r"^\s*-\s+(.*)$", line)
            if item and key:
                if not isinstance(meta.get(key), list):
                    meta[key] = []
                meta[key].append(_scalar(item.group(1)))
                continue
            kv = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
            if kv:
                key = kv.group(1)
                meta[key] = _scalar(kv.group(2)) if kv.group(2).strip() else []
    sections = {s.strip().lower() for s in re.findall(r"^##\s+(.+)$", body, re.M)}
    return meta, sections


def _passes(status: dict[str, Any], item_id: str) -> bool:
    for it in status.get("items", []):
        if it.get("id") == item_id:
            return bool(it.get("passes"))
    return False


def evaluate_release_readiness(
    manifest: dict[str, Any],
    *,
    model_card_path: Path | None = None,
    roadmap_status: dict[str, Any] | None = None,
    repo_root: Path = REPO_ROOT,
) -> dict[str, Any]:
    blockers: list[str] = []
    comps = {c["name"]: c for c in manifest.get("components", [])}
    present: set[str] = set()

    for name, c in comps.items():
        path = c.get("path")
        ok = True
        if path and not path.startswith(("http://", "https://")) and not (repo_root / path).exists():
            blockers.append(f"component_path_missing:{name}:{path}")
            ok = False
        lic = c.get("license", "")
        allowed = ACCEPTABLE_BY_CATEGORY.get(c.get("category", ""), set())
        if allowed is not None and lic not in allowed:
            blockers.append(f"license_not_acceptable:{name}:{c.get('category')}:{lic}")
            ok = False
        for up in c.get("upstream", []):
            if up.get("license") not in PERMISSIVE_UPSTREAM:
                blockers.append(f"upstream_license_incompatible:{name}:{up.get('name')}:{up.get('license')}")
                ok = False
        if c.get("category") == "weights" and c.get("format") and c["format"] not in WEIGHT_FORMATS_OK:
            blockers.append(f"weights_not_safetensors:{name}:{c['format']}")
            ok = False
        if ok:
            present.add(name)

    target = manifest.get("target_class", "III")
    met = None
    needed: list[str] = []
    for cls in CLASS_ORDER:
        needed.extend(CLASS_REQUIREMENTS[cls])
        if all(n in present for n in needed):
            met = cls
        else:
            break
    for cls in CLASS_ORDER:
        for n in CLASS_REQUIREMENTS[cls]:
            if n not in comps:
                if CLASS_ORDER.index(cls) <= CLASS_ORDER.index(target):
                    blockers.append(f"missing_component:{n}")
        if cls == target:
            break

    weights = comps.get("model_parameters_final", {})
    card_path = Path(model_card_path) if model_card_path else None
    if card_path is None and "model_card" in comps and comps["model_card"].get("path"):
        card_path = repo_root / comps["model_card"]["path"]
    if card_path and card_path.exists():
        meta, sections = parse_model_card(card_path.read_text(encoding="utf-8"))
        for k in REQUIRED_CARD_METADATA:
            if not meta.get(k):
                blockers.append(f"model_card_missing_metadata:{k}")
        for s in REQUIRED_CARD_SECTIONS:
            if not any(s in t for t in sections):
                blockers.append(f"model_card_missing_section:{s}")
        card_lic = str(meta.get("license", ""))
        if weights.get("license") and card_lic and card_lic.lower() != weights["license"].lower():
            blockers.append(f"model_card_license_mismatch:{card_lic}!={weights['license']}")
    else:
        blockers.append("model_card_unreadable")

    status = roadmap_status if roadmap_status is not None else {}
    for dep in DEPENDENCIES:
        if not _passes(status, dep):
            blockers.append(f"dependency_not_passed:{dep}")

    blockers = list(dict.fromkeys(blockers))
    return {
        "release": manifest.get("release"),
        "target_class": target,
        "mof_class_met": met,
        "status": "READY_FOR_OWNER_PUBLISH" if not blockers else "BLOCKED",
        "components_ok": sorted(present),
        "blockers": blockers,
        "publish_is_public_post": True,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    ap.add_argument("--status", default=str(DEFAULT_STATUS))
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args(argv)
    status = json.loads(Path(a.status).read_text(encoding="utf-8"))
    report = evaluate_release_readiness(load_manifest(Path(a.manifest)), roadmap_status=status)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if a.strict and report["status"] != "READY_FOR_OWNER_PUBLISH" else 0


if __name__ == "__main__":
    sys.exit(main())
