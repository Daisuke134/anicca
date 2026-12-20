"""TDD tests for R-5 Error Discovery & Promptfoo Assertion Generator."""
import json
from pathlib import Path
import yaml

from evals.promptfoo.error_discovery import (
    discover_failure_modes,
    generate_promptfoo_regressions,
    run_error_discovery_pipeline,
)


def test_detects_rapid_claim_release_and_repeated_task_failures():
    records = [
        {
            "ts": "2026-12-11T00:26:29+09:00",
            "agent": "@gemini (box loop)",
            "task": "T1211-0023-TG-GH-PRESENCE",
            "action": "release claim",
            "status": "failed",
            "outcome": "failed",
            "duration_s": 3,
        },
        {
            "ts": "2026-12-11T00:26:54+09:00",
            "agent": "@gemini (box loop)",
            "task": "T1211-0023-TG-GH-PRESENCE",
            "action": "release claim",
            "status": "failed",
            "outcome": "failed",
            "duration_s": 2,
        },
        {
            "ts": "2026-12-11T00:57:58+09:00",
            "agent": "@command-code (box loop)",
            "task": "T1211-0023-TAKEOVER-ASO-ALL",
            "action": "deliver",
            "status": "done",
            "outcome": "done",
            "duration_s": 1814,
        },
    ]

    report = discover_failure_modes(records)
    assert report["status"] == "failures_detected"
    assert report["total_records"] == 3
    assert report["real_failure_count"] == 2
    assert report["synthetic_failure_count"] == 0
    assert report["clusters"]["rapid_claim_release_failure"]["count"] == 2
    assert "T1211-0023-TG-GH-PRESENCE" in report["repeated_failed_tasks"]


def test_separates_real_and_synthetic_failures_strictly():
    records = [
        {
            "source": "companion_turn",
            "pillar": "product",
            "text": "User asked for sleep advice",
            "outcome": {"passed": False, "error": "tone_mismatch"},
            "is_synthetic": True,
        },
        {
            "source": "x_post",
            "pillar": "socials",
            "text": "Real post failed hook check",
            "outcome": {"passed": False, "error": "weak_hook"},
            "is_synthetic": False,
        },
    ]

    report = discover_failure_modes(records)
    assert report["real_failure_count"] == 1
    assert report["synthetic_failure_count"] == 1

    cases = generate_promptfoo_regressions(report)
    assert len(cases) == 1
    assert cases[0]["metadata"]["is_synthetic"] is False
    assert cases[0]["metadata"]["failure_mode"] == "pillar_outcome_failure"


def test_scrubs_pii_from_reports_and_generated_promptfoo_cases():
    records = [
        {
            "source": "companion_turn",
            "pillar": "product",
            "text": "Contact alice@example.com or 090-1234-5678 for help",
            "outcome": {"passed": False, "error": "pii_leak_risk"},
            "is_synthetic": False,
        }
    ]

    report = discover_failure_modes(records)
    serialized_report = json.dumps(report, ensure_ascii=False)
    assert "alice@example.com" not in serialized_report
    assert "090-1234-5678" not in serialized_report
    assert "[REDACTED_EMAIL]" in serialized_report
    assert "[REDACTED_PHONE]" in serialized_report

    cases = generate_promptfoo_regressions(report)
    dumped = yaml.safe_dump(cases, allow_unicode=True)
    assert "alice@example.com" not in dumped
    assert "090-1234-5678" not in dumped


def test_clean_traces_produce_clean_report_and_zero_cases():
    records = [
        {
            "task": "T1211-0000-OK",
            "status": "done",
            "outcome": "done",
            "duration_s": 120,
        }
    ]
    report = discover_failure_modes(records)
    assert report["status"] == "clean"
    assert report["real_failure_count"] == 0
    assert report["clusters"] == {}
    assert generate_promptfoo_regressions(report) == []


def test_pipeline_reads_jsonl_and_writes_report_and_yaml(tmp_path: Path):
    trace_file = tmp_path / "traces.jsonl"
    trace_file.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "task": "T-FAIL-1",
                        "action": "release claim",
                        "status": "failed",
                        "outcome": "failed",
                        "duration_s": 4,
                    }
                ),
                json.dumps(
                    {
                        "task": "T-OK-1",
                        "action": "deliver",
                        "status": "done",
                        "outcome": "done",
                        "duration_s": 40,
                    }
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    out_report = tmp_path / "report.json"
    out_yaml = tmp_path / "regressions.yaml"

    report = run_error_discovery_pipeline(
        trace_paths=[trace_file],
        report_output_path=out_report,
        promptfoo_output_path=out_yaml,
    )
    assert report["real_failure_count"] == 1
    assert out_report.exists()
    assert out_yaml.exists()

    loaded_yaml = yaml.safe_load(out_yaml.read_text(encoding="utf-8"))
    assert isinstance(loaded_yaml, list)
    assert len(loaded_yaml) == 1
    assert loaded_yaml[0]["assert"][0]["type"] == "javascript"


def test_detect_language_mismatch_flags_japanese_leakage_in_non_ja_locales():
    from evals.promptfoo.error_discovery import detect_language_mismatch

    assert detect_language_mismatch("en", "深呼吸してみましょう") is True
    assert detect_language_mismatch("fr-FR", "Take a breath こんにちは") is True
    assert detect_language_mismatch("es", "Respira profundo テスト") is True
    assert detect_language_mismatch("en", "Take one slow breath right now.") is False
    assert detect_language_mismatch("ja", "深呼吸してみましょう") is False
    assert detect_language_mismatch("ja-JP", "テスト") is False


def test_discover_failure_modes_emits_kana_free_promptfoo_assertion_for_language_mismatch():
    records = [
        {
            "task": "ios-chat-en-1",
            "pillar": "product",
            "lang": "en",
            "text": "こんにちは、今日はどうですか？",
            "status": "done",
            "is_synthetic": False,
        },
        {
            "task": "ios-chat-ja-1",
            "pillar": "product",
            "lang": "ja",
            "text": "こんにちは、今日はどうですか？",
            "status": "done",
            "is_synthetic": False,
        },
        {
            "task": "ios-chat-fr-synth",
            "pillar": "product",
            "lang": "fr",
            "text": "テスト応答",
            "status": "done",
            "is_synthetic": True,
        },
    ]
    report = discover_failure_modes(records)
    assert report["status"] == "failures_detected"
    assert report["real_failure_count"] == 1
    assert report["synthetic_failure_count"] == 1
    assert "language_mismatch_leakage" in report["clusters"]

    cases = generate_promptfoo_regressions(report)
    assert len(cases) == 1
    js_values = [a["value"] for a in cases[0]["assert"]]
    assert any("\u3040-\u309F" in v for v in js_values)


def test_detect_cross_modal_language_mismatch_blocks_audio_screen_caption_drift():
    from evals.promptfoo.error_discovery import (
        detect_cross_modal_language_mismatch,
        discover_failure_modes,
        generate_promptfoo_regressions,
    )

    assert detect_cross_modal_language_mismatch(
        "ja", caption_lang="ja", audio_lang="ja", screen_text_lang="ja"
    ) is False
    assert detect_cross_modal_language_mismatch(
        "en-US", caption_lang="en", audio_lang="silent", screen_text_lang="en"
    ) is False
    assert detect_cross_modal_language_mismatch(
        "ja", caption_lang="ja", audio_lang="en", screen_text_lang="en"
    ) is True
    assert detect_cross_modal_language_mismatch(
        "en", caption_lang="en", audio_lang="unknown", screen_text_lang="en"
    ) is True

    traces = [
        {
            "task": "post-mascot-ja",
            "pillar": "socials",
            "account_lang": "ja",
            "caption_lang": "ja",
            "audio_lang": "en",
            "screen_text_lang": "en",
            "status": "ok",
            "is_synthetic": False,
        }
    ]
    report = discover_failure_modes(traces)
    assert "cross_modal_language_mismatch" in report["clusters"]
    cases = generate_promptfoo_regressions(report)
    assert any(c["metadata"]["failure_mode"] == "cross_modal_language_mismatch" for c in cases)


def test_detect_paywall_offer_mismatch_and_funnel_redirect_error():
    from evals.promptfoo.error_discovery import (
        detect_funnel_redirect_error,
        detect_paywall_offer_mismatch,
        discover_failure_modes,
    )

    assert detect_paywall_offer_mismatch("Start your 7-day free trial", intro_offer_active=False) is True
    assert detect_paywall_offer_mismatch("月額¥980プラン", intro_offer_active=False) is False
    assert detect_paywall_offer_mismatch("Start your 7-day free trial", intro_offer_active=True) is False
    assert detect_funnel_redirect_error(400) is True
    assert detect_funnel_redirect_error(302) is False

    report = discover_failure_modes([
        {"pillar": "revenue", "text": "7日間無料トライアル", "intro_offer_active": False, "is_synthetic": False},
        {"pillar": "revenue", "text": "/go/anicca", "redirect_status": 400, "is_synthetic": False},
    ])
    assert "paywall_free_trial_offer_mismatch" in report["clusters"]
    assert "funnel_redirect_http_error" in report["clusters"]


def test_detect_missing_priority_marker_in_escalation():
    from evals.promptfoo.error_discovery import (
        detect_missing_priority_marker,
        discover_failure_modes,
    )

    assert detect_missing_priority_marker("(P0) GB-309-PROOF-PRIORITY-2130", is_escalation=True) is False
    assert detect_missing_priority_marker("Please check GB-309", is_escalation=True) is True
    assert detect_missing_priority_marker("Please check GB-309", is_escalation=False) is False

    report = discover_failure_modes([
        {
            "pillar": "agent_skill",
            "escalation_message": "GB-309 nudge lacked priority marker",
            "is_escalation": True,
            "is_synthetic": False,
        },
    ])
    assert "missing_escalation_priority_marker" in report["clusters"]


def test_detect_missing_proof_artifact():
    from evals.promptfoo.error_discovery import (
        detect_missing_proof_artifact,
        discover_failure_modes,
    )

    assert detect_missing_proof_artifact(
        {"proof_artifact_path": "proofs/gb309.md", "proof_committed": True},
        requires_proof=True,
    ) is False
    assert detect_missing_proof_artifact({"proof_committed": False}, requires_proof=True) is True
    assert detect_missing_proof_artifact({"proof_file_missing": True}) is True

    report = discover_failure_modes([
        {
            "pillar": "agent_skill",
            "task": "GB-309-PROOF",
            "requires_proof": True,
            "proof_committed": False,
            "is_synthetic": False,
        },
    ])
    assert "missing_proof_artifact" in report["clusters"]


def test_detect_unsettled_code_conflict_from_live_gb309_trace():
    from evals.promptfoo.error_discovery import (
        detect_unsettled_code_conflict,
        discover_failure_modes,
    )

    assert detect_unsettled_code_conflict({"status": "done", "rc": 0, "text": "merged cleanly"}) is False
    assert detect_unsettled_code_conflict({"unsettled_code_conflict": True, "rc": 0}) is True
    assert detect_unsettled_code_conflict(
        {
            "rc": 0,
            "text": "GB-309-HARDCODE-2245 failed rc=0 unsettled code conflict in team/metrics/twin-preregistrations.jsonl; engine diff kept at team/command-code/out/GB-309-HARDCODE-2245.patch (2251s); claim released",
        }
    ) is True

    report = discover_failure_modes([
        {
            "pillar": "agent_skill",
            "task": "GB-309-HARDCODE-2245",
            "rc": 0,
            "status": "blocked",
            "text": "failed rc=0 unsettled code conflict in team/metrics/twin-preregistrations.jsonl; engine diff kept at team/command-code/out/GB-309-HARDCODE-2245.patch",
            "is_synthetic": False,
        },
        {
            "pillar": "agent_skill",
            "task": "SYNTH-CONFLICT",
            "unsettled_code_conflict": True,
            "is_synthetic": True,
        },
    ])
    assert report["real_failure_count"] == 1
    assert report["synthetic_failure_count"] == 1
    assert "unsettled_code_conflict" in report["clusters"]


def test_detect_social_account_temp_lock_from_live_x326_trace():
    from evals.promptfoo.error_discovery import (
        detect_social_account_temp_lock,
        discover_failure_modes,
    )

    assert detect_social_account_temp_lock({"status": "done", "text": "9/9 verified"}) is False
    assert detect_social_account_temp_lock({"error_code": 326}) is True
    assert detect_social_account_temp_lock(
        {
            "status": "blocked",
            "text": "BLOCKED by X error 326 temp lock on @diceai0 (https://x.com/account/access, phone app QR needed)",
        }
    ) is True

    report = discover_failure_modes([
        {
            "pillar": "socials",
            "task": "b1220-0130",
            "status": "blocked",
            "text": "X error 326 temp lock confirmed 2nd consecutive run (https://x.com/account/access phone QR required)",
            "is_synthetic": False,
        },
        {
            "pillar": "socials",
            "task": "SYNTH-X326",
            "x_error_code": 326,
            "is_synthetic": True,
        },
    ])
    assert report["real_failure_count"] == 1
    assert report["synthetic_failure_count"] == 1
    assert "social_account_temp_lock" in report["clusters"]


def test_detect_deliverable_no_diff_mismatch_from_live_trace():
    from evals.promptfoo.error_discovery import (
        detect_deliverable_no_diff_mismatch,
        discover_failure_modes,
    )

    assert detect_deliverable_no_diff_mismatch(
        {"claimed_files_changed": ["a.py"], "committed_files": ["a.py"]}
    ) is False
    assert detect_deliverable_no_diff_mismatch(
        {"claimed_files_changed": ["team/life/SCHEDULE-2026-12.md"], "committed_files": []}
    ) is True
    assert detect_deliverable_no_diff_mismatch(
        {
            "rc": 0,
            "text": "T1212-2140-SCHEDULE-UPKEEP failed rc=0 deliverable FAILED-NO-DIFF: Files Changed names files not in this commit: team/life/SCHEDULE-2026-12.md",
        }
    ) is True

    report = discover_failure_modes([
        {
            "pillar": "agent_skill",
            "task": "T1212-2140-SCHEDULE-UPKEEP",
            "rc": 0,
            "status": "blocked",
            "text": "deliverable FAILED-NO-DIFF: Files Changed names files not in this commit: team/life/SCHEDULE-2026-12.md",
            "is_synthetic": False,
        },
        {
            "pillar": "agent_skill",
            "task": "SYNTH-NO-DIFF",
            "deliverable_no_diff": True,
            "is_synthetic": True,
        },
    ])
    assert report["real_failure_count"] == 1
    assert report["synthetic_failure_count"] == 1
    assert "deliverable_no_diff_mismatch" in report["clusters"]


def test_detect_analytics_collector_auth_error_from_live_traces():
    from evals.promptfoo.error_discovery import (
        detect_analytics_collector_auth_error,
        discover_failure_modes,
    )

    assert detect_analytics_collector_auth_error({"collector_status": 200, "text": "ok"}) is False
    assert detect_analytics_collector_auth_error({"collector_status": 403}) is True
    assert detect_analytics_collector_auth_error(
        {"text": "SIM-P-013..016 comparison attempted (Mixpanel 403, undecidable)"}
    ) is True
    assert detect_analytics_collector_auth_error(
        {"text": "PostHog unknown (needsAuth, collector unreadable)"}
    ) is True

    report = discover_failure_modes([
        {
            "pillar": "eval",
            "task": "user-simulation-loop-cycle-022",
            "text": "SIM-P-013..016 comparison attempted (Mixpanel 403, undecidable)",
            "is_synthetic": False,
        },
        {
            "pillar": "eval",
            "task": "SYNTH-AUTH-403",
            "analytics_auth_error": True,
            "is_synthetic": True,
        },
    ])
    assert report["real_failure_count"] == 1
    assert report["synthetic_failure_count"] == 1
    assert "analytics_collector_auth_error" in report["clusters"]


def test_detect_token_budget_skip_streak_from_live_trace():
    from evals.promptfoo.error_discovery import (
        detect_token_budget_skip_streak,
        discover_failure_modes,
    )

    assert detect_token_budget_skip_streak({"token_skip_streak": 0, "text": "ok"}) is False
    assert detect_token_budget_skip_streak({"token_skip_streak": 1}) is False
    assert detect_token_budget_skip_streak({"token_skip_streak": 3}) is True
    assert detect_token_budget_skip_streak(
        {"text": "self-improvement: escalate token-skip streak x3 (2026-12-17-19) to monitoring lane"}
    ) is True

    report = discover_failure_modes([
        {
            "pillar": "eval",
            "task": "self-improvement-daily-2026-12-20",
            "text": "self-improvement daily 2026-12-20: token-skip x3 escalated, 0 cards",
            "is_synthetic": False,
        },
        {
            "pillar": "eval",
            "task": "SYNTH-TOKEN-SKIP",
            "token_skip_streak": 3,
            "is_synthetic": True,
        },
    ])
    assert report["real_failure_count"] == 1
    assert report["synthetic_failure_count"] == 1
    assert "token_budget_skip_streak" in report["clusters"]


def test_detect_liveness_reassignment_thrash_from_live_watchdog_trace():
    from evals.promptfoo.error_discovery import (
        detect_liveness_reassignment_thrash,
        discover_failure_modes,
    )

    assert detect_liveness_reassignment_thrash({"reassigned_count": 0, "text": "codex STALE→ALIVE"}) is False
    assert detect_liveness_reassignment_thrash({"reassigned_count": 20}) is True
    assert detect_liveness_reassignment_thrash(
        {"text": "liveness-watchdog ALERT: applications STALE→STALE（再配分 20 件 -> @pickle）"}
    ) is True

    report = discover_failure_modes([
        {
            "pillar": "agent_skill",
            "task": "liveness-watchdog-1005",
            "text": "liveness-watchdog: 2026-12-20 10:05 JST events=1 reassigned=20 changed=6",
            "is_synthetic": False,
        },
        {
            "pillar": "agent_skill",
            "task": "SYNTH-WATCHDOG-THRASH",
            "liveness_thrash": True,
            "is_synthetic": True,
        },
    ])
    assert report["real_failure_count"] == 1
    assert report["synthetic_failure_count"] == 1
    assert "liveness_reassignment_thrash" in report["clusters"]
