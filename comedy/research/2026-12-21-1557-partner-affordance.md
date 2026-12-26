# Partner-playable consequence: human agency, not AI monologue
2026-12-21 15:57 JST — PARTIAL / NO PROMOTION

## Hypothesis
Given an established fictional AI role and human correction, a consequence that gives the human a safe, optional physical reaction may improve the pair and episode, even if the line alone is not funnier. Compare against a plausible verbal consequence, not a deliberately broken baseline. Neither should contain the human's actual punchline. Do not force performance, use real device actions, or use physical risk. Not a requirement for every beat; a short verbal line can be better.

## Evidence and data card
Main c1cc9b4a942a664de35c34417dc2aef0c900f705; Skill blob 2241937f20c334db8f95f79a0e1c80dc5817742f. [Kaneko](../feedback/KANEKO-2026-11-15.md) emphasizes the human actor's reaction and role clarity, [teacher 12/06](../feedback/TEACHER-2026-12-06-DUO-DEFAULT.md) emphasizes stable instability, surprise and short ending; [12/20 review](../feedback/REVIEW-2026-12-20-VARIETY.md) requires one beat, varied causal mechanism and response wait. Latest feedback directory listing has five files, latest dated 12/20. [Issue 10153](https://github.com/Daisuke134/anicca/issues/10153) separates boke/tsukkomi/pair/episode/personal/benefit. [Issue 10150](https://github.com/Daisuke134/anicca/issues/10150) role transport and consent. Original 8 paired prompts and 16 generated text candidates by the current ChatGPT in one chat, not separate inference sessions, no independent ratings. Exact model build, seed, temperature unavailable. A/B conditions differ in semantic consequences, not a controlled causal estimate; both can invite physical reactions. No physical action or audience response actually occurred. Development only, no fixed test/holdout exposure. No prior corpus-wide semantic duplicate audit. No third-party texts or recordings. License/publication OFF until rights review.

## Actual counts
{
  "cases": 8,
  "generated_ai_lines": 16,
  "unique_lines": 16,
  "position_balance": {
    "candidate_A": 4,
    "candidate_B": 4
  },
  "unicode_codepoints": {
    "a": 219,
    "b": 284,
    "mean_a": 27.375,
    "mean_b": 35.5
  },
  "independent_generations": 0,
  "new_open_weight_inferences": 0,
  "training_steps": 0,
  "human_ratings": 0,
  "judge_ratings": 0,
  "audience_observations": 0,
  "additional_paid_compute_usd": 0
}

Data: [data.json](./2026-12-21-1557-partner-affordance/data.json); [blinded packet](./2026-12-21-1557-partner-affordance/blind-review.json); [Node reproduction](./2026-12-21-1557-partner-affordance/audit.cjs). Counts and balanced positions actually computed in JavaScript. Separate Node execution not yet done. Blinding only removes condition names, not stylistic cues, and this mapping is visible to authors. Keep key separate from external evaluator. Avoid reusing this exposed set as holdout.

## Evaluation to preregister
Compare frozen canonical Skill versus a small appended candidate on fresh scenario families, same model/decoding budget and independent generations. Text-alone relevance, funniness and novelty; actor-playability and optional response freedom rated by separate evaluator; pair/episode funniness; actual audio/observed laughter only with consent, separate from text judgments. Randomize order and counterbalance delivery/actors; repeated audience observations cluster by viewer and episode. Include text-only cases where reaction is best left verbal, start/end and emergency safety controls; no loss of fixed stage gates. Do not promote on character counts or structural checks. No extra turn, no actual commands, safe stationary mime only. Ordinary conversation: humor only when welcome; no inference of consent from silence. Human chooses the reaction, AI waits.

## External references and rights
The Theater Stage as Laboratory (2025): https://aclanthology.org/2025.chum-1.10/ discusses embodiment, timing, audience interaction and live evaluation. Six-axis Oogiri: https://arxiv.org/abs/2511.09133 human/LLM criterion divergence; use evaluation concepts, not dataset. Oogiri-Master builder https://github.com/CyberAgentAILab/oogiri-dataset-builder code MIT, source data rights separate; no crawl. New Yorker dataset https://nextml.github.io/caption-contest-data/index.html noncommercial, excluded. Qwen2.5-0.5B-Instruct https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct Apache-2.0 model card, not loaded.

## Runtime and publication
Remote Mac online but command rejected: monthly Desktop Commander quota paused, do not retry/reconnect until reset. Local container: torch installed; transformers/tokenizers/llama_cpp absent; no HF or torch cache or /models or /mnt/models; huggingface.co DNS temporary failure; Node v22.16.0 available. No new open-weight inference, training, independent judge, real stage regression, actor test or human laughter. Research route source main products/anicca-products/apps/landing/app/research/page.tsx (blob 33496650c63690bec7c86be5f183f2fe065e3f3e); no site modification. PR #10193 remains draft; prior comparison main 13 commits ahead of merge-base, draft 16 commits ahead; no merge or promotion. Protected scripts not modified. Immediate recording of new authorized feedback as a candidate is required; no fabricated reactions.
