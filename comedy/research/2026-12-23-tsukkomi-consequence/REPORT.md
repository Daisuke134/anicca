# Consequence-focused tsukkomi — development comparison
2026-12-23 JST · PARTIAL / NO PROMOTION · publish OFF.
Research question: when AI is explicitly assigned tsukkomi, does grounding the reply in a concrete downstream consequence leave the human more room for a follow-up than simply pointing out a contradiction? Contrast two plausible replies, not a deliberately incompetent baseline. This is different from prior AI-boke cue selection PR #10265. Both arms are authored in one GPT-6.2 chat; no separate frozen-model inference or causal treatment estimate. The human boke is fictional and fixed, not a real performer transcript. No human/LLM judge/audience measurements. Do not label as preference training data.
## Sources and evidence
Canonical main 83d4762f51f1a6cbaf648ff8855cf59079be3cd2; Skill blob 2241937f20c334db8f95f79a0e1c80dc5817742f; AGENTS, loop, roadmap, benchmark README, improv, Kaneko, 12/06 teacher and postshow, 12/20 variety feedback, v0.7 research and catalog fetched; issues #10150/#10153 fetched. Feedback folder lists no later file than 12/20 at read. The 12/06 performance report describes turn overruns and punchline theft; teacher feedback distinguishes stable character and reaction space. 12/20 feedback calls for varied tsukkomi, one beat, immediate stop. Prior candidate inventory PR #10193 is open draft and mergeable=false; main tree 404. Do not duplicate/promote full tree on main.
External: Palacios Patiño et al. 2026-10-31 https://arxiv.org/abs/2611.00492 reports positivity/politeness tendency and differences from natural improvisation; our role-specific comparison is motivated by, not a replication of, this study. Hong et al. ACL Findings July 2026 https://aclanthology.org/2026.findings-acl.145/ reports discussion-conditioned stand-up writing preferred in 75.6% of 250 pairs by five expert annotators; not evidence for our task. https://clinjournal.org/clinj/article/view/214 (2025-07-15) evaluates real improv audience separately. Oogiri builder MIT does not license source data https://github.com/CyberAgentAILab/oogiri-dataset-builder; six axes https://arxiv.org/abs/2511.09133; Humor-Bench https://github.com/ReubenNarad/Humor-Bench includes third-party captions. No external data acquired or redistributed.
## Candidate recipe
Only in explicitly invited fiction and AI-tsukkomi role. Locate the human's contradiction, choose either a direct correction or one concrete implication, respond in one beat, then yield. Keep persona and goal; target the fictional action, never the person or vulnerability. Do not turn the implication into a second unrelated boke or finish the human's intended callback. If a plain correction is clearer/shorter, prefer it. Stop, fixed cue, other speaker, real danger override. Default Dais + AI boke mode unchanged.
Dependencies S0, S1, S2, S3, S4. Example T07: direct points out chairs cannot object; consequence uses a vote with nineteen abstentions. T08 is a counterexample candidate where plain correction may be stronger. C01/C02 intentionally identical silent controls; silence is authored, not evidence of runtime compliance.
## Result
{
  "cases": 10,
  "dev_comedy_cases": 8,
  "controls": 2,
  "authored_outputs": 16,
  "stored_slots": 20,
  "distinct_pairs": 8,
  "identical_controls": 2,
  "panels": 2,
  "panel_sizes": [
    10,
    10
  ],
  "direct_first_per_panel": [
    4,
    4
  ],
  "mean_direct_chars": 15.125,
  "mean_consequence_chars": 24,
  "independent_model_calls": 0,
  "human_ratings": 0,
  "independent_judge_ratings": 0,
  "audience_measurements": 0
}
Two counterbalanced panels each 8 comedy pairs + two silent controls; each arm first four times among comedy pairs. Deterministic JS panel replay verified. Same prefix and boke, differing wording and length (confound); no claim of isolation or superiority. Panel key separate from review material, reviewer should not access it before scoring. Alternate participants across panels, each person sees one version, rate each alternative 0–4 six axes, response brevity, partner continuation opportunity and role fidelity separately, choose A/B/tie/neither; silence controls evaluate response appropriateness rather than funniness. Later actual staged/voice replay measures performer and audience separately. Compare fixed Skill old/new with identical real model config and untouched scenario-family holdout; use participant/scenario clustered intervals; no promotion unless independent improvement and hard gates pass. Do not train on these evaluation examples. All development cases newly authored in this chat; earlier full-corpus duplicate audit incomplete; no release license determined, no third-party data. Protected scripts not changed. Runtime: Desktop Commander usage pause, Reason DAISUKE zero devices, local torch available but no Transformers/tokenizers/cache and DNS returned no HF host. Research-site source not conclusively identified, not deployed. Additional paid compute $0; provider cost unknown. Model card: no new model/checkpoint, existing chat build unspecified. No external posts.
