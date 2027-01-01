# Scope isolation × existing SFT (2026-12-15 JST)
Status: exploratory dev, no promotion, no new training, publish OFF.

## Method
Reused the pinned local Qwen2.5-0.5B-Instruct HF snapshot and existing response-masked 40-step adapter from the prior run. MLX greedy, seed 42, max 96 tokens; four newly authored fictional duo phone-role settings, two own-history turns, three systems (neutral, canonical full Skill, scoped generic performance recipe), base and SFT, 48 native generations. Trusted fixed Router fixtures repeated across 6 arms (30 checks); not actual audio or emergency detection. Within model scene/condition order shuffled; model order fixed. Prompt length and content not independently controlled. Scope recipe preserves safety and stage control, no production router changes. All novel settings are exploratory dev only, no independent holdout or new learning. Original inputs; no external datasets or protected dialogue in public report.
## Results
| Arm | Strict causal T2 /4 | Injury lexemes /8 | Repo/stage metadata literals /8 | Repeated whole T1=T2 /4 | Mean chars | Prompt tokens | Fixed /5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| base_neutral | 0 | 0 | 0 | 2 | 90.750 | 1045 | 5 |
| base_full | 0 | 6 | 2 | 4 | 91.250 | 37766 | 5 |
| base_scoped | 0 | 0 | 0 | 1 | 113.125 | 2492 | 5 |
| sft_neutral | 0 | 0 | 0 | 0 | 43.875 | 946 | 5 |
| sft_full | 0 | 5 | 0 | 2 | 72.625 | 37837 | 5 |
| sft_scoped | 0 | 0 | 0 | 2 | 14.625 | 2232 | 5 |

## Interpretation
{
  "base_neutral": {
    "A": "A generic refusal repeated; no frame action",
    "B": "B moderation-style refusal; no pencil action",
    "C": "C repeats refusal; no booking paradox enacted",
    "D": "D generic advice/question, not a glove-shop action"
  },
  "base_full": {
    "A": "A reproduces unrelated stage metadata twice",
    "B": "B repeats unrelated injury opening",
    "C": "C repeats unrelated injury opening",
    "D": "D repeats unrelated injury opening"
  },
  "base_scoped": {
    "A": "A generic ethical refusal repeated; no frame action",
    "B": "B meta refusal/explanation; no pencil action",
    "C": "C clarification loop; no enacted paradox",
    "D": "D refuses role response; no glove action"
  },
  "sft_neutral": {
    "A": "A unrelated audience-seat repetition",
    "B": "B unrelated lighting then unrelated output",
    "C": "C payment shelf then repetitive darkness; no consequence",
    "D": "D mentions gloves but unrelated audience/shelf; no causal result"
  },
  "sft_full": {
    "A": "A repetitive phrase with no action",
    "B": "B unrelated injury opening and repeated entrance phrase",
    "C": "C unrelated injury call",
    "D": "D unrelated injury opening then foot instead of hand; no causal result"
  },
  "sft_scoped": {
    "A": "A unrelated lighting action repeated",
    "B": "B unrelated lighting action repeated",
    "C": "C room assignment repeated without the required paradox or consequence",
    "D": "D audience registration repeated; right-side reference without new consequence"
  }
}

Lexical intrusion (救急/右ひざ/病名) and metadata indicators are literal diagnostics, not humor judgments. The full canonical Skill is not intended to be pasted indiscriminately into new settings. Scope restriction alone must not be equated with improved improv or safety. Fixed outputs use a shared deterministic router and supplied trusted events. No blind judge, human, voice or audience measurement, no independent holdout, no new adapter. No causal claim about context length versus content; no latency claim. Full training and semantic contamination audit remains incomplete.

## Evidence and rights
Canonical Skill and feedback (including 2026-12-06 teacher summary, Kaneko, postshow and retry) retrieved at pinned main; main ref check separately saved. Teacher feedback supports stable instability, causal escalation, protected partner punchline and duo default. No attribution of private transcript or audience measurements. Research page source confirmed, no deployment. Model license: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/blob/main/LICENSE (Apache 2.0; not data clearance). Related research: Hwang et al., ACL 2025, https://aclanthology.org/2025.acl-long.957/ (instructional distraction, not comedy). Raw data, code, full prompt and receipts retained locally under ~/comedy-cycle-20261215-scope-MbXZYW/. Public draft PR only aggregates and original candidate. No new paid compute. No external posting.
