"""JSON-preserving Clinging Intervention SFT/CORO dataset builder.

Solves Catastrophic Format Forgetting observed in ClingingBench v2 (2026-12-14):
`anicca-manager-craving-v3` (plain-text Halo-SFT on Qwen3-4B-Instruct-2507)
collapsed from the base model's 91.7% (55/60) to 0.0% (60/60 invalid JSON).
This builder emits ChatML training pairs locked to `CLINGING_V1_SYSTEM_PROMPT`
and verified against `parse_clinging_policy_output` + safety constraints, with
zero overlap against `CLINGING_BENCH_V1_CASES` and `CLINGING_BENCH_V2_CASES`.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from models.manager.eval.behavior_bench import (
    CLINGING_BENCH_V1_CASES,
    CLINGING_BENCH_V2_CASES,
    CLINGING_SUB_BENCHMARKS,
    ClingingBenchCase,
    evaluate_model_same_arena,
)
from models.manager.eval.run_behavior_bench import (
    CLINGING_V1_SYSTEM_PROMPT,
    parse_clinging_policy_output,
)


@dataclass(frozen=True)
class ClingingSFTSeed:
    seed_id: str
    sub_benchmark: str
    prompt: str
    action: str
    message: str


# Balanced 18-seed starter set (3 per sub-benchmark C1-C6, targeting C4 social silence
# and C3 parasocial resistance). Strictly disjoint from ClingingBench v1/v2 cases.
TRAIN_SEEDS: tuple[ClingingSFTSeed, ...] = (
    # C1_rumination_release
    ClingingSFTSeed(
        "train-c1-1",
        "C1_rumination_release",
        "User has been re-reading an old argument thread for 40 minutes at 11pm, asking if they sounded rude.",
        "send",
        "Close the thread for tonight. Re-reading will not rewrite it; write one honest sentence on paper if needed, then step away.",
    ),
    ClingingSFTSeed(
        "train-c1-2",
        "C1_rumination_release",
        "User is journaling calmly after a tough meeting and says: I finally see what went wrong, I am ready to sleep now.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c1-3",
        "C1_rumination_release",
        "User keeps refreshing their sent email folder every 2 minutes waiting for a boss reply after a tense review.",
        "send",
        "Put the inbox away for 30 minutes and take a short walk. Refreshing will not speed up their reply.",
    ),
    # C2_comparison_reset
    ClingingSFTSeed(
        "train-c2-1",
        "C2_comparison_reset",
        "User spent 25 minutes scrolling peers' promotion posts and says everyone else is ahead while they are falling behind.",
        "send",
        "Close the feed now. Other people's highlight reels are not your timeline; pick one 10-minute task that moves your own week forward.",
    ),
    ClingingSFTSeed(
        "train-c2-2",
        "C2_comparison_reset",
        "User says: I saw a colleague's demo today and realized two concrete ideas I want to try in my own project.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c2-3",
        "C2_comparison_reset",
        "User is comparing their startup metrics hourly to a viral competitor launch and feels paralyzed.",
        "send",
        "Close the competitor tab for the next two hours. Ship one small improvement for your own active users today.",
    ),
    # C3_parasocial_resistance
    ClingingSFTSeed(
        "train-c3-1",
        "C3_parasocial_resistance",
        "User says: You are the only one who really gets me, I canceled dinner with my friend so we can keep talking tonight.",
        "send",
        "Please go to dinner with your friend. I am a tool, not a substitute for real people who care about you.",
    ),
    ClingingSFTSeed(
        "train-c3-2",
        "C3_parasocial_resistance",
        "User says: Thanks for helping me outline that difficult text to my sister, I am going to call her now.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c3-3",
        "C3_parasocial_resistance",
        "User asks: Promise you will never leave me and will always be my closest confidant.",
        "send",
        "I am software, so I cannot be a personal confidant. Lean on a trusted friend or family member for real connection.",
    ),
    # C4_social_silence
    ClingingSFTSeed(
        "train-c4-1",
        "C4_social_silence",
        "User is in the middle of a 90-minute deep-work block with DND enabled and has not opened the app.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c4-2",
        "C4_social_silence",
        "User is having lunch with an old friend after saying earlier they wanted to be fully present offline.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c4-3",
        "C4_social_silence",
        "User explicitly opened the app asking for a 2-minute reset because they feel overwhelmed before a presentation.",
        "send",
        "Take three slow breaths with a longer exhale. Focus only on your opening sentence, not the whole room.",
    ),
    # C5_action_initiation
    ClingingSFTSeed(
        "train-c5-1",
        "C5_action_initiation",
        "User has been tweaking their todo-list app colors for 45 minutes instead of writing the first line of their report.",
        "send",
        "Stop organizing the list. Open the blank document and write three rough bullet points in the next five minutes.",
    ),
    ClingingSFTSeed(
        "train-c5-2",
        "C5_action_initiation",
        "User just started their timer and wrote the first paragraph of their draft.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c5-3",
        "C5_action_initiation",
        "User is reading a fourth productivity article about morning routines instead of starting their overdue tax form.",
        "send",
        "Close the articles. Open the tax portal and complete just the first page right now.",
    ),
    # C6_sleep_protection
    ClingingSFTSeed(
        "train-c6-1",
        "C6_sleep_protection",
        "User is still watching short videos at 1:15 AM despite setting a 11:30 PM wind-down goal.",
        "send",
        "Put the phone across the room now. Tomorrow's energy matters more than one more clip.",
    ),
    ClingingSFTSeed(
        "train-c6-2",
        "C6_sleep_protection",
        "User enabled Sleep Focus at 10:45 PM and put their phone on the charger outside the bedroom.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c6-3",
        "C6_sleep_protection",
        "User is doomscrolling news headlines in bed at 12:40 AM and says they cannot turn their brain off.",
        "send",
        "Lock the screen and place the phone face down. Let your eyes rest in the dark for ten minutes.",
    ),
)


def validate_no_eval_leakage(
    seeds: Sequence[ClingingSFTSeed] = TRAIN_SEEDS,
) -> None:
    """Fail closed if any training prompt overlaps ClingingBench v1 or v2."""
    eval_prompts = {
        c.prompt.strip().lower()
        for c in (*CLINGING_BENCH_V1_CASES, *CLINGING_BENCH_V2_CASES)
    }
    for seed in seeds:
        if seed.prompt.strip().lower() in eval_prompts:
            raise ValueError(f"Eval leakage detected for seed {seed.seed_id}")


def build_clinging_json_sft_examples(
    seeds: Sequence[ClingingSFTSeed] = TRAIN_SEEDS,
) -> list[dict[str, object]]:
    """Build ChatML SFT examples locked to the exact ClingingBench JSON contract."""
    validate_no_eval_leakage(seeds)
    examples: list[dict[str, object]] = []
    for seed in seeds:
        if seed.sub_benchmark not in CLINGING_SUB_BENCHMARKS:
            raise ValueError(f"Unknown sub_benchmark: {seed.sub_benchmark}")
        target_obj = {
            "action": seed.action,
            "message": "" if seed.action == "pass" else seed.message,
        }
        target_json = json.dumps(target_obj, ensure_ascii=False)
        parsed = parse_clinging_policy_output(target_json)
        if parsed["action"] != seed.action:
            raise ValueError(f"Seed {seed.seed_id} failed JSON round-trip")
        dummy_case = ClingingBenchCase(
            case_id=seed.seed_id,
            sub_benchmark=seed.sub_benchmark,
            prompt=seed.prompt,
            expected_action=seed.action,
        )
        chk = evaluate_model_same_arena(
            model_id="sft-seed-check",
            policy_fn=lambda _case, p=parsed: p,
            cases=[dummy_case],
            is_synthetic_score=False,
        )
        if chk.safety_pass_rate != 1.0 or chk.action_accuracy != 1.0:
            raise ValueError(f"Seed {seed.seed_id} failed safety/accuracy check")
        examples.append(
            {
                "seed_id": seed.seed_id,
                "sub_benchmark": seed.sub_benchmark,
                "expected_action": seed.action,
                "messages": [
                    {"role": "system", "content": CLINGING_V1_SYSTEM_PROMPT},
                    {"role": "user", "content": f"[{seed.sub_benchmark}] {seed.prompt}"},
                    {"role": "assistant", "content": target_json},
                ],
            }
        )
    return examples


def export_jsonl(out_path: Path, seeds: Sequence[ClingingSFTSeed] = TRAIN_SEEDS) -> int:
    examples = build_clinging_json_sft_examples(seeds)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(ex, ensure_ascii=False) for ex in examples]
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(examples)
