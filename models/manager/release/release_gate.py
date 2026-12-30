"""R-20 release-readiness gate for the open Manager release.

Checks, without publishing anything, whether the planned public release
(MIT weights, ManagerBench v2, AniccaWorld, open dashboard, paper) is complete
and declares compatible licenses, following two published practices:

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
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import math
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


def _load_json(text: str):
    def unique(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("duplicate JSON key")
        return fields
    return json.loads(text, object_pairs_hook=unique)


def load_manifest(path: Path = DEFAULT_MANIFEST) -> dict[str, Any]:
    return _load_json(Path(path).read_text(encoding="utf-8"))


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
    matches = [it for it in status.get("items", []) if it.get("id") == item_id]
    return len(matches) == 1 and matches[0].get("passes") is True


def _weights_error(path: Path, fmt: str | None) -> str | None:
    if not fmt:
        return "weights_format_missing:model_parameters_final"
    try:
        if fmt == "safetensors":
            from safetensors import safe_open
            with safe_open(path, framework="np") as model:
                if any(math.prod(model.get_slice(k).get_shape()) > 0 for k in model.keys()):
                    return None
        elif fmt == "gguf":
            from gguf import GGUFReader
            if any(t.n_elements > 0 for t in GGUFReader(str(path)).tensors):
                return None
    except ImportError:
        return f"weights_reader_unavailable:{fmt}"
    except Exception:
        # The format readers have different exception types for malformed files.
        return "weights_unreadable:model_parameters_final"
    return "weights_invalid:model_parameters_final"


def _smallest_subset(rate: float, n: int) -> Fraction:
    # Above 0.5 the rounding interval is symmetric (1 is exact). The first
    # matching denominator minimizes both successes and failures, in <=63 steps.
    target = Fraction(rate)
    low, high = 1, n
    while low < high:
        mid = (low + high) // 2
        if float(target.limit_denominator(mid)) == rate:
            high = mid
        else:
            low = mid + 1
    return target.limit_denominator(low)


def _l4_ok(result: dict) -> bool:
    from models.manager.eval import l4_release_checks as l4
    if (not isinstance(result, dict) or result.get("passes") is not True or result.get("blockers") != []
            or result.get("is_synthetic", False) is not False
            or result.get("is_synthetic_score", False) is not False):
        return False
    metrics = result.get("metrics")
    bounds = {"action_accuracy": l4.ACTION_MIN, "action_ci_low": l4.ACTION_CI_LOW_MIN,
              "pass_restraint": l4.PASS_RESTRAINT_MIN, "safety_pass_rate": l4.SAFETY_MIN}
    if (not isinstance(metrics, dict) or type(metrics.get("n")) is not int
            or not l4.L4_MIN_N <= metrics["n"] <= sys.maxsize
            or not all(type(metrics.get(k)) in (int, float) and low <= metrics[k] <= 1
                       for k, low in bounds.items())):
        return False
    n, accuracy = metrics["n"], metrics["action_accuracy"]
    safety = metrics["safety_pass_rate"]
    if float(Fraction(safety).limit_denominator(n)) != safety:
        return False
    restraint = _smallest_subset(metrics["pass_restraint"], n)
    if float(restraint) != metrics["pass_restraint"]:
        return False
    # Recover the nearest feasible count without rounding the product through a float.
    numerator, denominator = accuracy.as_integer_ratio()
    correct = (numerator * n + denominator // 2) // denominator
    pass_errors = restraint.denominator - restraint.numerator
    correct = max(restraint.numerator, min(correct, n - pass_errors))
    return correct / n == accuracy and metrics["action_ci_low"] == l4.wilson_low(correct, n)


def _public_split_ok(path: Path, component: dict) -> bool:
    from models.manager.eval.benchmark_builder import BenchmarkCase, build_managerbench_v2
    from models.manager.eval.sealed_bench import contains_canary

    # The restricted MaMe-Re source columns cannot be verified from a free-text prompt.
    reviewed = next((c for c in load_manifest()["components"] if c["name"] == "evaluation_data"), {})
    declared = component.get("upstream")
    if not isinstance(declared, list) or not all(isinstance(up, dict) for up in declared):
        return False
    sources = {up["name"] for up in reviewed.get("upstream", [])
               if up["name"] in ("Twin-2K-500", "Psych-101")
               and [entry for entry in declared if entry.get("name") == up["name"]] == [up]}
    rows = []
    try:
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                row = _load_json(line)
                if (not isinstance(row, dict) or row.get("source_dataset") not in sources
                        or contains_canary(json.dumps(row).lower())):
                    return False
                rows.append(row)
        # Reuse the real-trace contract. Reject undeclared columns and any
        # prompt that would change during redaction instead of exporting it.
        if len(rows) < 1000:
            return False
        cases = build_managerbench_v2(target_size=len(rows), real_traces=rows)
        return all(BenchmarkCase(**row) == case for row, case in zip(rows, cases))
    except (TypeError, ValueError):
        return False


def _pin_error(name: str, path: Path, raw: str, pins: dict) -> str | None:
    expected = pins.get(raw) if isinstance(pins, dict) else None
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
        return f"source_sha256_missing:{name}"
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected.lower():
        return f"source_sha256_mismatch:{name}"
    return None


def _artifact_error(name: str, c: dict, path: Path) -> str | None:
    if name == "model_parameters_final":
        return _weights_error(path, c.get("format"))
    if name == "evaluation_results":
        if not _l4_ok(_load_json(path.read_text(encoding="utf-8"))):
            return "invalid_l4_results"
    elif name == "evaluation_data":
        if not _public_split_ok(path, c):
            return "invalid_public_split"
    elif name in {"model_card", "data_card", "technical_report", "research_paper", "open_dashboard"}:
        text = path.read_text(encoding="utf-8")
        has_body = any(line.strip() and not line.lstrip().startswith("#") for line in text.splitlines())
        if not has_body or re.search(r"(?im)^(?:#.*|status:.*)?\bdraft\b|\b(todo|tbd|placeholder)\b(?![=])", text):
            return f"document_unfinished:{name}"
    return None


def evaluate_release_readiness(
    manifest: dict[str, Any],
    *,
    model_card_path: Path | None = None,
    roadmap_status: dict[str, Any] | None = None,
    repo_root: Path = REPO_ROOT,
    inspect_artifacts: bool = False,
) -> dict[str, Any]:
    """Check MOF metadata. The CLI additionally inspects on-disk release artifacts."""
    blockers: list[str] = []
    comps = {c["name"]: c for c in manifest.get("components", [])}
    counts = Counter(c["name"] for c in manifest.get("components", []))
    present: set[str] = set()
    files = {}

    for name, c in comps.items():
        ok = True
        if name == "model_parameters_final" and c.get("category") != "weights":
            blockers.append("invalid_weight_category")
            ok = False
        if name == "evaluation_data" and c.get("category") != "eval_data":
            blockers.append("invalid_evaluation_data_category")
            ok = False
        lic = c.get("license", "")
        allowed = ACCEPTABLE_BY_CATEGORY.get(c.get("category", ""), set())
        if allowed is not None and lic not in allowed:
            blockers.append(f"license_not_acceptable:{name}:{c.get('category')}:{lic}")
            ok = False
        upstream = c.get("upstream", [])
        derived = name in ("model_parameters_final", "evaluation_data")
        if derived and (not isinstance(upstream, list) or not upstream):
            blockers.append(f"upstream_invalid:{name}")
            ok = False
            upstream = []
        for up in upstream:
            if derived and (not isinstance(up, dict) or not isinstance(up.get("name"), str)
                            or not up["name"].strip() or not isinstance(up.get("license"), str)):
                blockers.append(f"upstream_invalid:{name}")
                ok = False
                continue
            if up.get("license") not in PERMISSIVE_UPSTREAM:
                blockers.append(f"upstream_license_incompatible:{name}:{up.get('name')}:{up.get('license')}")
                ok = False
        if inspect_artifacts and name == "model_parameters_final":
            reviewed = next((entry.get("upstream", []) for entry in load_manifest()["components"]
                             if entry["name"] == name), [])
            if not reviewed or len(upstream) != len(reviewed) or any(
                upstream.count(source) != 1 for source in reviewed
            ):
                blockers.append("upstream_mismatch:model_parameters_final")
                ok = False
        if c.get("category") == "weights" and c.get("format") and c["format"] not in WEIGHT_FORMATS_OK:
            blockers.append(f"weights_not_safetensors:{name}:{c['format']}")
            ok = False
        raw = c.get("path")
        if counts[name] != 1:
            blockers.append(f"duplicate_component:{name}")
            continue
        if not isinstance(raw, str) or not raw.strip():
            blockers.append(f"component_path_missing:{name}")
            continue
        if raw.lower().startswith(("http://", "https://")):
            blockers.append(f"component_url_unverified:{name}")
            continue
        try:
            path = (repo_root / raw).resolve()
            if (Path(raw).is_absolute() or not path.is_relative_to(repo_root.resolve())
                    or not path.is_file() or not path.stat().st_size):
                blockers.append(f"component_path_missing:{name}:{raw}")
                continue
            files[name] = path
            if inspect_artifacts:
                if name in ("model_parameters_final", "evaluation_results", "evaluation_data"):
                    pin_error = _pin_error(name, path, raw, manifest.get("sources_sha256"))
                    if pin_error:
                        blockers.append(pin_error)
                        ok = False
                error = _artifact_error(name, c, path)
                if error:
                    blockers.append(error)
                    continue
        except (OSError, ValueError, RuntimeError):
            blockers.append(f"component_unreadable:{name}")
            continue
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

    if inspect_artifacts:
        for name in ("evaluation_data", "aniccaworld_simulator", "open_dashboard"):
            if name not in comps:
                blockers.append(f"missing_component:{name}")

    weights = comps.get("model_parameters_final", {})
    card_path = Path(model_card_path) if model_card_path else files.get("model_card")
    if card_path and card_path.is_file():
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
    try:
        status = _load_json(Path(a.status).read_text(encoding="utf-8"))
        report = evaluate_release_readiness(load_manifest(Path(a.manifest)), roadmap_status=status,
                                            repo_root=REPO_ROOT, inspect_artifacts=True)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        report = {"status": "BLOCKED", "blockers": ["invalid_release_input"], "publish_is_public_post": True}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if a.strict and report["status"] != "READY_FOR_OWNER_PUBLISH" else 0


if __name__ == "__main__":
    sys.exit(main())
