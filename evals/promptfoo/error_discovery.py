"""R-5: Automated Error Discovery & Promptfoo Regression Generator.

Implements the LangChain Eval Engineering / ai-evals-course axial-coding loop
deterministically on Anicca agent-loop and product/socials/revenue JSONL traces:
1. Strict Zero-PII scrubbing via `scrub_pii`.
2. Strict separation between real (`is_synthetic=False`) and synthetic records.
3. Failure-mode clustering + repeated-task detection.
4. Machine-verifiable Promptfoo regression test case generation (YAML).
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
from typing import Any, Iterable

import yaml

from evals.promptfoo.trace_ingestor import scrub_pii

_RAPID_FAILURE_THRESHOLD_S = 10
_JAPANESE_KANA_RE = re.compile(r"[\u3040-\u309F\u30A0-\u30FF]")


def _normalize_lang_base(lang: str | None) -> str:
    if not lang or not isinstance(lang, str):
        return ""
    norm = lang.strip().lower().replace("_", "-")
    return norm.split("-", 1)[0] if norm else ""


def detect_language_mismatch(locale: str | None, text: str | None) -> bool:
    """Return True if a non-Japanese locale receives Japanese Hiragana/Katakana leakage."""
    if not locale or not text:
        return False
    norm = locale.strip().lower().replace("_", "-")
    if not norm or norm == "ja" or norm.startswith("ja-"):
        return False
    return bool(_JAPANESE_KANA_RE.search(text))


def detect_cross_modal_language_mismatch(
    account_lang: str | None,
    *,
    caption_lang: str | None = None,
    audio_lang: str | None = None,
    screen_text_lang: str | None = None,
) -> bool:
    """Return True if any social-asset modality (caption/audio/screen) disagrees with account_lang.

    Allows explicit 'none' or 'silent' on audio_lang for verified silent assets, and flags
    'unknown' or mismatched language codes (derived from live ops incident 313b3c702 / 7cf29e600).
    """
    acct = _normalize_lang_base(account_lang)
    if not acct:
        return False
    for modality, raw_val in (
        ("caption_lang", caption_lang),
        ("audio_lang", audio_lang),
        ("screen_text_lang", screen_text_lang),
    ):
        if raw_val is None:
            continue
        norm = _normalize_lang_base(raw_val)
        if modality == "audio_lang" and norm in ("none", "silent"):
            continue
        if not norm or norm == "unknown" or norm != acct:
            return True
    return False



_FREE_TRIAL_COPY_RE = re.compile(
    r"(free\s*trial|days?\s*free|try\s*for\s*free|無料トライアル|無料体験|日間無料)",
    re.IGNORECASE,
)


def detect_paywall_offer_mismatch(
    text: str | None,
    *,
    intro_offer_active: bool | None = None,
) -> bool:
    """Return True if paywall/offer copy promises a free trial when ASC intro_offer_active is False (GB-312 / #10114)."""
    if intro_offer_active is not False or not text:
        return False
    return bool(_FREE_TRIAL_COPY_RE.search(text))


def detect_funnel_redirect_error(redirect_status: Any) -> bool:
    """Return True if a conversion redirect endpoint returns HTTP 4xx/5xx (GB-313 / #10113)."""
    if isinstance(redirect_status, bool) or not isinstance(redirect_status, int):
        return False
    return redirect_status >= 400



_PRIORITY_MARKER_RE = re.compile(r"(?:\(P[0-3]\)|\[P[0-3]\]|\bP[0-3]:)", re.IGNORECASE)


def detect_missing_priority_marker(
    text: str | None,
    *,
    is_escalation: bool | None = None,
) -> bool:
    """Return True if an escalation/nudge lacks an explicit loop priority marker like (P0) (incident ead4453c7)."""
    if is_escalation is not True:
        return False
    if not text or not isinstance(text, str):
        return True
    return not bool(_PRIORITY_MARKER_RE.search(text))



def detect_missing_proof_artifact(
    record: dict[str, Any] | None,
    *,
    requires_proof: bool | None = None,
) -> bool:
    """Return True if a task requiring a proof artifact omits proof_artifact_path or proof_committed (e0b00e8b3/9edeb4045)."""
    if not isinstance(record, dict):
        return bool(requires_proof)
    if record.get("proof_file_missing") is True:
        return True
    needs_proof = requires_proof if requires_proof is not None else bool(record.get("requires_proof"))
    if not needs_proof:
        return False
    path = record.get("proof_artifact_path")
    committed = record.get("proof_committed")
    if not isinstance(path, str) or not path.strip():
        return True
    if committed is False:
        return True
    return False


_UNSETTLED_CONFLICT_RE = re.compile(
    r"(?:unsettled\s+code\s+conflict|merge\s+conflict.*\.patch|engine\s+diff\s+kept\s+at\s+\S+\.patch)",
    re.IGNORECASE,
)


def detect_unsettled_code_conflict(record: dict[str, Any] | None) -> bool:
    """Return True if a worker run exited (even rc=0) blocked by an unsettled git conflict (2026-12-19 23:34 JST GB-309-HARDCODE-2245)."""
    if not isinstance(record, dict):
        return False
    if record.get("unsettled_code_conflict") is True:
        return True
    conflict_files = record.get("conflict_files")
    if isinstance(conflict_files, list) and any(str(f).strip() for f in conflict_files):
        return True
    if isinstance(conflict_files, str) and conflict_files.strip():
        return True
    for key in ("error", "text", "message", "summary", "outcome"):
        val = record.get(key)
        if isinstance(val, str) and _UNSETTLED_CONFLICT_RE.search(val):
            return True
    return False


_SOCIAL_TEMP_LOCK_RE = re.compile(
    r"(?:\b(?:x|twitter)\s+error\s+326\b|\berror\s*[:=]?\s*326\b|temp(?:orary)?\s+lock|x\.com/account/access|account\s+temporarily\s+locked)",
    re.IGNORECASE,
)


def detect_social_account_temp_lock(record: dict[str, Any] | None) -> bool:
    """Return True if a social posting trace hits an account temp lock such as X error 326 (2026-12-20 01:34/02:21 JST @diceai0)."""
    if not isinstance(record, dict):
        return False
    if record.get("account_locked") is True or record.get("x_error_code") == 326:
        return True
    err_code = record.get("error_code")
    if err_code == 326 or str(err_code).strip() == "326":
        return True
    for key in ("error", "text", "message", "summary", "outcome"):
        val = record.get(key)
        if isinstance(val, str) and _SOCIAL_TEMP_LOCK_RE.search(val):
            return True
    return False


_NO_DIFF_MISMATCH_RE = re.compile(
    r"(?:FAILED-NO-DIFF|Files\s+Changed\s+names\s+files\s+not\s+in\s+this\s+commit)",
    re.IGNORECASE,
)


def detect_deliverable_no_diff_mismatch(record: dict[str, Any] | None) -> bool:
    """Return True if a deliverable claims Files Changed not actually present in the commit (2026-12-20 07:19 JST T1212-2140)."""
    if not isinstance(record, dict):
        return False
    if record.get("deliverable_no_diff") is True:
        return True
    claimed = record.get("claimed_files_changed")
    committed = record.get("committed_files")
    if isinstance(claimed, list) and isinstance(committed, list):
        committed_set = {str(x).strip() for x in committed if str(x).strip()}
        for item in claimed:
            if str(item).strip() and str(item).strip() not in committed_set:
                return True
    for key in ("error", "text", "message", "summary", "outcome"):
        val = record.get(key)
        if isinstance(val, str) and _NO_DIFF_MISMATCH_RE.search(val):
            return True
    return False


_ANALYTICS_AUTH_ERR_RE = re.compile(
    r"(?:mixpanel\s*(?:http\s*)?(?:401|403)|posthog\s*(?:unknown\s*)?\(?needsAuth|collector\s+unreadable|analytics.*(?:401|403|needsAuth))",
    re.IGNORECASE,
)


def detect_analytics_collector_auth_error(record: dict[str, Any] | None) -> bool:
    """Return True if analytics/telemetry readback fails auth (Mixpanel 403 in e9427546f / PostHog needsAuth in 0fb8615fd)."""
    if not isinstance(record, dict):
        return False
    if record.get("analytics_auth_error") is True:
        return True
    status = record.get("collector_status") or record.get("analytics_status")
    if status in (401, 403, "401", "403", "needsAuth"):
        return True
    for key in ("error", "text", "message", "summary", "outcome"):
        val = record.get(key)
        if isinstance(val, str) and _ANALYTICS_AUTH_ERR_RE.search(val):
            return True
    return False


_TOKEN_SKIP_STREAK_RE = re.compile(
    r"(?:token[-_\s]?skip\s*(?:streak\s*)?(?:x|>=?)?\s*([2-9]|\d{2,})|budget[-_\s]?skip\s*streak)",
    re.IGNORECASE,
)


def detect_token_budget_skip_streak(
    record: dict[str, Any] | None,
    *,
    min_streak: int = 2,
) -> bool:
    """Return True if a scheduled loop hits repeated token-budget skips (2026-12-20 08:51 JST efb161f53 token-skip x3)."""
    if not isinstance(record, dict):
        return False
    streak = record.get("token_skip_streak")
    if isinstance(streak, int) and not isinstance(streak, bool) and streak >= min_streak:
        return True
    for key in ("error", "text", "message", "summary", "outcome"):
        val = record.get(key)
        if isinstance(val, str) and _TOKEN_SKIP_STREAK_RE.search(val):
            return True
    return False


_LIVENESS_THRASH_RE = re.compile(
    r"(?:STALE\s*(?:→|->)\s*STALE|liveness-watchdog.*reassigned\s*=\s*(?:[5-9]|\d{2,}))",
    re.IGNORECASE,
)


def detect_liveness_reassignment_thrash(
    record: dict[str, Any] | None,
    *,
    min_reassigned: int = 5,
) -> bool:
    """Return True if liveness-watchdog repeatedly thrashes STALE->STALE reassignments (2026-12-20 09:50-10:05 JST 7bfe33521)."""
    if not isinstance(record, dict):
        return False
    if record.get("liveness_thrash") is True:
        return True
    reassigned = record.get("reassigned_count")
    if isinstance(reassigned, int) and not isinstance(reassigned, bool) and reassigned >= min_reassigned:
        return True
    for key in ("error", "text", "message", "summary", "outcome"):
        val = record.get(key)
        if isinstance(val, str) and _LIVENESS_THRASH_RE.search(val):
            return True
    return False


def _classify_failure_mode(record: dict[str, Any]) -> str | None:
    """Return a canonical failure mode name if the trace represents a failure."""
    if detect_liveness_reassignment_thrash(record):
        return "liveness_reassignment_thrash"

    if detect_token_budget_skip_streak(record):
        return "token_budget_skip_streak"

    if detect_analytics_collector_auth_error(record):
        return "analytics_collector_auth_error"

    if detect_deliverable_no_diff_mismatch(record):
        return "deliverable_no_diff_mismatch"

    if detect_social_account_temp_lock(record):
        return "social_account_temp_lock"

    if detect_unsettled_code_conflict(record):
        return "unsettled_code_conflict"

    if detect_missing_proof_artifact(record):
        return "missing_proof_artifact"

    if detect_missing_priority_marker(
        record.get("escalation_message") or record.get("text") or record.get("task"),
        is_escalation=record.get("is_escalation"),
    ):
        return "missing_escalation_priority_marker"

    if detect_funnel_redirect_error(record.get("redirect_status")):
        return "funnel_redirect_http_error"

    if detect_paywall_offer_mismatch(
        record.get("response") or record.get("text"),
        intro_offer_active=record.get("intro_offer_active"),
    ):
        return "paywall_free_trial_offer_mismatch"

    account_lang = record.get("account_lang")
    if isinstance(account_lang, str) and any(
        k in record for k in ("caption_lang", "audio_lang", "screen_text_lang")
    ):
        if detect_cross_modal_language_mismatch(
            account_lang,
            caption_lang=record.get("caption_lang"),
            audio_lang=record.get("audio_lang"),
            screen_text_lang=record.get("screen_text_lang"),
        ):
            return "cross_modal_language_mismatch"

    locale = record.get("lang") or record.get("locale")
    response_text = record.get("response") or record.get("text")
    if isinstance(locale, str) and isinstance(response_text, str):
        if detect_language_mismatch(locale, response_text):
            return "language_mismatch_leakage"

    status = str(record.get("status") or "").strip().lower()
    outcome = record.get("outcome")

    if isinstance(outcome, dict):
        if outcome.get("passed") is False or outcome.get("error"):
            return "pillar_outcome_failure"
        return None

    outcome_str = str(outcome or "").strip().lower()
    if status == "failed" or outcome_str == "failed":
        duration_s = record.get("duration_s")
        action = str(record.get("action") or "").strip().lower()
        if (
            isinstance(duration_s, (int, float))
            and duration_s <= _RAPID_FAILURE_THRESHOLD_S
            and ("claim" in action or "release" in action)
        ):
            return "rapid_claim_release_failure"
        return "generic_agent_failure"

    return None


def _sanitize_failure_sample(record: dict[str, Any], failure_mode: str) -> dict[str, Any]:
    """Extract a PII-scrubbed, minimal summary of a failed trace record."""
    outcome = record.get("outcome")
    error_detail = ""
    if isinstance(outcome, dict):
        error_detail = scrub_pii(str(outcome.get("error") or ""))
    else:
        error_detail = scrub_pii(str(outcome or record.get("status") or ""))

    return {
        "failure_mode": failure_mode,
        "task": scrub_pii(str(record.get("task") or "")),
        "agent": scrub_pii(str(record.get("agent") or "")),
        "pillar": scrub_pii(str(record.get("pillar") or record.get("platform") or "unknown")),
        "action": scrub_pii(str(record.get("action") or "")),
        "text": scrub_pii(str(record.get("text") or "")),
        "error": error_detail,
        "duration_s": record.get("duration_s"),
        "is_synthetic": bool(record.get("is_synthetic", False)),
    }


def discover_failure_modes(records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Cluster failed traces into canonical failure modes with strict real/synthetic separation."""
    total_records = 0
    real_failure_count = 0
    synthetic_failure_count = 0
    real_task_failures: Counter[str] = Counter()
    clusters: dict[str, dict[str, Any]] = {}
    samples_by_mode: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for record in records:
        total_records += 1
        mode = _classify_failure_mode(record)
        if mode is None:
            continue

        is_synthetic = bool(record.get("is_synthetic", False))
        sample = _sanitize_failure_sample(record, mode)

        if is_synthetic:
            synthetic_failure_count += 1
            continue

        real_failure_count += 1
        if sample["task"]:
            real_task_failures[sample["task"]] += 1

        if mode not in clusters:
            clusters[mode] = {
                "count": 0,
                "tasks": [],
                "pillars": [],
                "samples": [],
            }
        clusters[mode]["count"] += 1
        if sample["task"] and sample["task"] not in clusters[mode]["tasks"]:
            clusters[mode]["tasks"].append(sample["task"])
        if sample["pillar"] and sample["pillar"] not in clusters[mode]["pillars"]:
            clusters[mode]["pillars"].append(sample["pillar"])
        if len(samples_by_mode[mode]) < 5:
            samples_by_mode[mode].append(sample)

    for mode, cluster in clusters.items():
        cluster["samples"] = samples_by_mode[mode]

    repeated_failed_tasks = sorted(
        task for task, count in real_task_failures.items() if count >= 2
    )

    return {
        "status": "failures_detected" if real_failure_count > 0 else "clean",
        "total_records": total_records,
        "real_failure_count": real_failure_count,
        "synthetic_failure_count": synthetic_failure_count,
        "repeated_failed_tasks": repeated_failed_tasks,
        "clusters": clusters,
    }


def generate_promptfoo_regressions(report: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert real failure clusters into deterministic Promptfoo regression test cases."""
    cases: list[dict[str, Any]] = []
    clusters: dict[str, dict[str, Any]] = report.get("clusters") or {}

    for mode, cluster in sorted(clusters.items()):
        samples = cluster.get("samples") or []
        if not samples:
            continue
        rep = samples[0]
        if rep.get("is_synthetic", False):
            continue

        pillar = rep.get("pillar") or "eval"
        prompt_summary = rep.get("text") or (
            f"Prevent {mode} on task {rep.get('task') or 'unknown'} "
            f"(action={rep.get('action') or 'unknown'})"
        )
        cases.append(
            {
                "description": f"Auto-discovered regression for {mode} (n={cluster.get('count', 1)})",
                "vars": {
                    "pillar": pillar,
                    "scenario": scrub_pii(prompt_summary),
                    "failure_mode": mode,
                },
                "assert": [
                    {
                        "type": "javascript",
                        "value": (
                            "output && typeof output === 'string' && "
                            "!output.includes('[REDACTED_EMAIL]') && "
                            "output.trim().length > 0"
                        ),
                    },
                    *(
                        [
                            {
                                "type": "javascript",
                                "value": "!/[\u3040-\u309F\u30A0-\u30FF]/.test(output)",
                            }
                        ]
                        if mode == "language_mismatch_leakage"
                        else (
                            [
                                {
                                    "type": "javascript",
                                    "value": (
                                        "(() => { const r = JSON.parse(output); "
                                        "return !((r.reasons || []).includes('cross_modal_language_mismatch')); })()"
                                    ),
                                }
                            ]
                            if mode == "cross_modal_language_mismatch"
                            else []
                        )
                    ),
                ],
                "metadata": {
                    "failure_mode": mode,
                    "observed_count": int(cluster.get("count", 1)),
                    "is_synthetic": False,
                },
            }
        )

    return cases


def load_jsonl_traces(trace_paths: Iterable[Path | str]) -> list[dict[str, Any]]:
    """Load trace records from one or more JSONL files, skipping blank lines."""
    records: list[dict[str, Any]] = []
    for raw_path in trace_paths:
        path = Path(raw_path)
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            records.append(json.loads(stripped))
    return records


def run_error_discovery_pipeline(
    trace_paths: Iterable[Path | str],
    report_output_path: Path | str | None = None,
    promptfoo_output_path: Path | str | None = None,
) -> dict[str, Any]:
    """Run full Error Discovery -> Promptfoo regression YAML generation pipeline."""
    records = load_jsonl_traces(trace_paths)
    report = discover_failure_modes(records)
    cases = generate_promptfoo_regressions(report)
    report["generated_regression_count"] = len(cases)

    if report_output_path is not None:
        report_target = Path(report_output_path)
        report_target.parent.mkdir(parents=True, exist_ok=True)
        report_target.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    if promptfoo_output_path is not None:
        yaml_target = Path(promptfoo_output_path)
        yaml_target.parent.mkdir(parents=True, exist_ok=True)
        yaml_target.write_text(
            yaml.safe_dump(cases, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )

    return report


def _main() -> int:
    parser = argparse.ArgumentParser(
        description="Run R-5 Error Discovery on JSONL trace files."
    )
    parser.add_argument(
        "--traces",
        nargs="+",
        required=True,
        help="One or more JSONL trace file paths.",
    )
    parser.add_argument(
        "--out-report",
        default=None,
        help="Optional JSON path for the Error Discovery report.",
    )
    parser.add_argument(
        "--out-promptfoo",
        default=None,
        help="Optional YAML path for generated Promptfoo regression cases.",
    )
    args = parser.parse_args()
    report = run_error_discovery_pipeline(
        trace_paths=args.traces,
        report_output_path=args.out_report,
        promptfoo_output_path=args.out_promptfoo,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
