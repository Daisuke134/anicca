# Character agency (2026-12-16)
Exploratory dev evaluation: common fictional phone role/world versus role/world plus a persistent character objective and a concrete action instruction. Three new scene families, four fixed partner turns per trajectory, own generated history, identical local model and sampling options. Intervention is bundled and not a canonical Skill ablation. Dec 6 teacher feedback and Kaneko motivate stable instability, active escalation and partner ownership. Canonical AGENTS.md and IMPROV-PLAYBOOK.md already emphasize character desires and concrete action. Related prior work (not reproduced): https://www.tandfonline.com/doi/full/10.1080/08839510590910237 discusses theatrical beliefs/desires/intentions and emergent narrative. Model card https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 . Length and stop metrics are diagnostic only; no independent quality evidence. No training, reward or training selection use, no raw dialogue publication.

{
  "control": {
    "n": 12,
    "mean_chars": 38.333333333333336,
    "nonempty_stop": 11,
    "cap": 1,
    "input_tokens": 2282,
    "output_tokens": 340,
    "wall_seconds": 13.450423999999998,
    "median_seconds": 0.9825886249999982,
    "adjacent_exact_repeat": 0,
    "meta_ai_assistant": 0
  },
  "agency": {
    "n": 12,
    "mean_chars": 57.083333333333336,
    "nonempty_stop": 8,
    "cap": 4,
    "input_tokens": 3029,
    "output_tokens": 476,
    "wall_seconds": 31.325903377999996,
    "median_seconds": 1.5944437295000018,
    "adjacent_exact_repeat": 0,
    "meta_ai_assistant": 0
  }
}
History checks: 24/24
No promotion.
