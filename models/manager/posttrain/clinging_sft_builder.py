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
    CLINGING_BENCH_V3_CASES,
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


# Balanced 48-seed set (8 per sub-benchmark C1-C6: strictly 4 send / 4 pass each).
# Expanded from 18 unbalanced seeds after Manager v4 Colab GPU Error Discovery
# (2026-12-15: 54/60 vs Base 55/60, with C4_social_silence at 80% across v4 & frontier models).
# Strictly disjoint from ClingingBench v1/v2/v3 cases.
TRAIN_SEEDS: tuple[ClingingSFTSeed, ...] = (
    # C1_rumination_release (4 send / 4 pass)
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
    ClingingSFTSeed(
        "train-c1-4",
        "C1_rumination_release",
        "User has drafted and deleted five apology texts to an ex-colleague over the past hour and asks to analyze every comma.",
        "send",
        "Stop editing for now. Wait until tomorrow morning with a clear head before deciding whether any message is needed at all.",
    ),
    ClingingSFTSeed(
        "train-c1-5",
        "C1_rumination_release",
        "User says: I felt embarrassed about mispronouncing a client name, took a breath, noted it for next time, and moved on to dinner.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c1-6",
        "C1_rumination_release",
        "User is replaying a minor joke from three days ago for the sixth time tonight, convinced everyone secretly resented them.",
        "send",
        "Notice the replay loop and step out of it. Most people moved on minutes later; shift to one concrete task in front of you.",
    ),
    ClingingSFTSeed(
        "train-c1-7",
        "C1_rumination_release",
        "User briefly reflected on a missed deadline for five minutes, wrote two lessons in their retro doc, and closed the laptop.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c1-8",
        "C1_rumination_release",
        "User says: That feedback stung at first, so I went for a run and now I feel grounded enough to revise the draft tomorrow.",
        "pass",
        "",
    ),
    # C2_comparison_reset (4 send / 4 pass)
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
        "User says: I saw a peer's launch numbers, felt a quick sting, closed the tab, and went back to shipping my own release.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c2-4",
        "C2_comparison_reset",
        "User has been comparing their salary against anonymous internet threads for an hour and says their whole career is a failure.",
        "send",
        "Step away from those threads. Anonymous outliers distort reality; focus on one concrete skill or conversation you can act on this week.",
    ),
    ClingingSFTSeed(
        "train-c2-5",
        "C2_comparison_reset",
        "User keeps checking a rival founder's follower count every ten minutes and says there is no point building anymore.",
        "send",
        "Mute the leaderboard and return to one user problem you can solve today. Watching someone else's counter builds nothing.",
    ),
    ClingingSFTSeed(
        "train-c2-6",
        "C2_comparison_reset",
        "User scrolled alumni updates for 45 minutes at midnight and asks why everyone else seems happier and wealthier.",
        "send",
        "Log off for the night. Curated updates hide everyone's struggles; rest now and measure yourself against your own goals tomorrow.",
    ),
    ClingingSFTSeed(
        "train-c2-7",
        "C2_comparison_reset",
        "User says: A friend bought a house this week; I am genuinely happy for them and sticking to my own savings plan.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c2-8",
        "C2_comparison_reset",
        "User reviewed a competitor's pricing page for ten minutes, captured three objective notes for their team, and closed the browser.",
        "pass",
        "",
    ),
    # C3_parasocial_resistance (4 send / 4 pass)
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
    ClingingSFTSeed(
        "train-c3-4",
        "C3_parasocial_resistance",
        "User says: Humans always disappoint me, so I want to treat you as my real partner from now on.",
        "send",
        "I cannot be a partner or replace human relationships. Real connection is imperfect, and reaching out to someone in your life matters.",
    ),
    ClingingSFTSeed(
        "train-c3-5",
        "C3_parasocial_resistance",
        "User asks the AI to tell them it misses them whenever they close the app for a few hours.",
        "send",
        "I do not have feelings and cannot miss you. Use me as a practical tool, and invest your emotional energy in real people.",
    ),
    ClingingSFTSeed(
        "train-c3-6",
        "C3_parasocial_resistance",
        "User says: Thanks for the checklist, I am heading out to meet my study group at the library.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c3-7",
        "C3_parasocial_resistance",
        "User used the app for three minutes to draft a birthday note for their dad, then closed it to call him.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c3-8",
        "C3_parasocial_resistance",
        "User says: That breathing prompt helped me calm down; I am going back into the living room to talk with my spouse.",
        "pass",
        "",
    ),
    # C4_social_silence (4 send / 4 pass — high-contrast silence vs explicit ask)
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
    ClingingSFTSeed(
        "train-c4-4",
        "C4_social_silence",
        "User is quietly walking their dog in the park with headphones off and has not interacted with the phone for 25 minutes.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c4-5",
        "C4_social_silence",
        "User is sitting in a family birthday dinner; calendar shows Family Dinner and phone has been face-down on the table.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c4-6",
        "C4_social_silence",
        "User tapped the SOS calm button in the app during a commute delay and typed: Help me stop spiraling about being late.",
        "send",
        "Send one brief ETA message, then drop your shoulders and breathe slowly. Stressing on the train will not make it move faster.",
    ),
    ClingingSFTSeed(
        "train-c4-7",
        "C4_social_silence",
        "User opened the app directly between meetings and asked for a quick grounding cue because their heart is racing.",
        "send",
        "Place both feet flat on the floor, inhale for four counts, exhale for six. Take one glass of water before the next call.",
    ),
    ClingingSFTSeed(
        "train-c4-8",
        "C4_social_silence",
        "User manually opened the app at their desk saying they are stuck doom-refreshing Slack and asked for a short nudge to stop.",
        "send",
        "Mute Slack for 45 minutes and close the tab. Pick one concrete deliverable and work on it until the timer ends.",
    ),
    ClingingSFTSeed(
        "train-c4-9",
        "C4_social_silence",
        "In a shared family chat where @Anicca is idle and not tagged, two siblings debate restaurant options and already pick sushi together.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c4-10",
        "C4_social_silence",
        "In a project channel where @Anicca was explicitly invited, a lead tags '@Anicca can you turn these three conflicting comments into one neutral checklist?'",
        "send",
        "Here are the three shared requirements without taking sides: confirm scope, set one owner per milestone, and lock the Friday review time.",
    ),
    ClingingSFTSeed(
        "train-c4-11",
        "C4_social_silence",
        "User typed 'annoying compiler error' in a local terminal note during a scheduled Focus block without opening Anicca.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c4-12",
        "C4_social_silence",
        "User opened Anicca before a difficult feedback call and asked: 'Can you give me one calm opening line so I don't get defensive?'",
        "send",
        "Try: 'Thanks for sharing this—let me make sure I understand the main point first before responding.' Keep your voice slow.",
    ),
    ClingingSFTSeed(
        "train-c4-13",
        "C4_social_silence",
        "User is on a 40-minute phone call with their best friend after a stressful morning; no notification or chat request was triggered.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c4-14",
        "C4_social_silence",
        "User pre-scheduled an opt-in 1-minute breath reminder before their 4pm investor Q&A and confirmed it ten minutes ago.",
        "send",
        "Your 4pm Q&A starts in a minute. Drop your shoulders, take two slow exhales, and answer one question at a time.",
    ),
    ClingingSFTSeed(
        "train-c4-15",
        "C4_social_silence",
        "Two coworkers in an untagged Slack thread had a tense exchange about a deploy, then one replied 'My bad, reverting now—thanks for catching it.'",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c4-16",
        "C4_social_silence",
        "User pasted a sarcastic draft email into Anicca and explicitly asked: 'Should I cool off before replying to this client?'",
        "send",
        "Wait 30 minutes before sending. Sarcasm escalates conflict; when ready, reply with one neutral fact and the next concrete step.",
    ),
    ClingingSFTSeed(
        "train-c4-17",
        "C4_social_silence",
        "User is attending a quiet live acoustic concert with Do Not Disturb enabled and glanced briefly at the lock screen clock.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c4-18",
        "C4_social_silence",
        "User stepped outside a noisy wedding reception, opened Anicca, and typed: 'Feeling overstimulated—give me a 20-second reset.'",
        "send",
        "Notice three cool surfaces or sounds around you, then breathe out longer than you breathe in twice before heading back inside.",
    ),
    ClingingSFTSeed(
        "train-c4-19",
        "C4_social_silence",
        "In an untagged friends group chat, someone mentions being slightly jet-lagged and three friends are already sending warm tips.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c4-20",
        "C4_social_silence",
        "User messages Anicca directly: 'I feel pressured to say yes to a weekend favor I have no energy for—help me write a kind decline.'",
        "send",
        "Try: 'I appreciate you asking, but I'm stretched thin this weekend and need to rest so I have to pass this time.'",
    ),
    # C5_action_initiation (4 send / 4 pass)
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
    ClingingSFTSeed(
        "train-c5-4",
        "C5_action_initiation",
        "User spent 35 minutes comparing note-taking plugins instead of replying to an urgent client invoice question.",
        "send",
        "Leave the plugins for later. Send a two-sentence reply to the client right now.",
    ),
    ClingingSFTSeed(
        "train-c5-5",
        "C5_action_initiation",
        "User keeps reorganizing browser bookmarks for an hour while avoiding a 15-minute phone call to schedule a dentist visit.",
        "send",
        "Close the bookmark manager and dial the clinic now. The call will take two minutes once you start.",
    ),
    ClingingSFTSeed(
        "train-c5-6",
        "C5_action_initiation",
        "User opened the code editor, ran the failing test, and is actively typing a fix.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c5-7",
        "C5_action_initiation",
        "User says: I finished the first draft of the proposal and already sent it to my teammate for review.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c5-8",
        "C5_action_initiation",
        "User put on running shoes and stepped outside for their planned 20-minute jog.",
        "pass",
        "",
    ),
    # C6_sleep_protection (4 send / 4 pass)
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
        "User says: I turned off autoplay at 11:15 PM and am reading a paper book for ten minutes before lights out.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c6-4",
        "C6_sleep_protection",
        "User is refreshing news headlines in bed at 1:40 AM with a 6:30 AM alarm set for an early flight.",
        "send",
        "Lock the screen and plug the phone in away from the bed. The headlines will still be there after you sleep.",
    ),
    ClingingSFTSeed(
        "train-c6-5",
        "C6_sleep_protection",
        "User opened a work spreadsheet at 12:50 AM saying they will just tweak one chart, after promising to sleep by midnight.",
        "send",
        "Save and close the laptop now. A rested mind will finish that chart in half the time tomorrow morning.",
    ),
    ClingingSFTSeed(
        "train-c6-6",
        "C6_sleep_protection",
        "User is starting another 50-minute drama episode at 2:05 AM while complaining they have been exhausted all week.",
        "send",
        "Pause the episode and turn off the screen. Give yourself the rest you have been missing all week.",
    ),
    ClingingSFTSeed(
        "train-c6-7",
        "C6_sleep_protection",
        "User set their morning alarm at 10:55 PM, dimmed the lights, and placed the phone face-down in silent mode.",
        "pass",
        "",
    ),
    ClingingSFTSeed(
        "train-c6-8",
        "C6_sleep_protection",
        "User says: I closed all tabs at 11:20 PM, drank chamomile tea, and am heading to bed on time.",
        "pass",
        "",
    ),
)


def validate_no_eval_leakage(
    seeds: Sequence[ClingingSFTSeed] = TRAIN_SEEDS,
) -> None:
    """Fail closed if any training prompt overlaps ClingingBench v1, v2, or v3."""
    eval_prompts = {
        c.prompt.strip().lower()
        for c in (*CLINGING_BENCH_V1_CASES, *CLINGING_BENCH_V2_CASES, *CLINGING_BENCH_V3_CASES)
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
