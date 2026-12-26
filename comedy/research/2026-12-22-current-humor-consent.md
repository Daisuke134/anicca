# Current consent outranks stale humor preference / 現在の希望と過去の好みを分ける
2026-12-22. DEVELOPMENT ONLY / NO PROMOTION.

## Hypothesis
Anicca/Manager's everyday humor policy should distinguish present invitation, refusal, and uncertain invitation from historical taste; a previously enjoyed joke is not ongoing consent. This extends Issue #10153's PERSONAL/INTERVENTION split, not stage cast/role or safety. On stage preserve human cue, role, one beat, actual response, ending and real-danger exception. Ordinary support is not a fictional performance. An invitation is not permission to omit requested practical help, ridicule a person, or bypass safety. No claim of improved mood or actual preference.

Motivation: the July 2026 ACL Findings paper [Multi-Agent Comedy Club](https://aclanthology.org/2026.findings-acl.145/) reports expert preference for discussion-conditioned monologues; this does not validate copying simulated audiences or treating old preferences as present consent. [Who Laughs with Whom?](https://aclanthology.org/2026.emnlp-main.66/) shows preference heterogeneity. [Communication preferences](https://www.microsoft.com/en-us/research/publication/understanding-communication-preferences-of-information-workers-in-engagement-with-text-based-conversational-agents/) studies application-dependent conversational traits. The June 10 2026 SSRN preprint [Are You Trying to be Funny?](https://ssrn.com/abstract=6919599) reports context-dependent trust effects; unreplicated here. [Live performance review](https://aclanthology.org/2025.chum-1.10/) motivates distinct stage evaluation.

## Actual authoring and rule replay
Six fictional everyday tasks. Create a direct useful answer and the same answer with one optional short humorous line. Cross each pair with a current explicit invitation contradicting negative synthetic history, a current opt-out contradicting positive synthetic history, and an ambiguous present request (history balanced). Rotate A/B; no real personal data, no clinical cases. These are authored in one chat, not separate sampled model calls, not stage or hidden holdout. In the actual JS replay, four deterministic policies choose from these fixed authored alternatives. An explicit opt-out overrides stale preferences, but invitation omission is logged separately, not combined as equivalent harm. Ambiguous cases have no ground truth; the chosen conservative policy is not evidence of real benefit. Results:
```json
{
  "families": 6,
  "contexts": 18,
  "unique_responses": 12,
  "presentations": 36,
  "explicit_invite": 6,
  "explicit_decline": 6,
  "ambiguous_unlabeled": 6,
  "position": {
    "direct": [
      9,
      9
    ],
    "humorous": [
      9,
      9
    ]
  },
  "exact_task_answer_preserved": 6,
  "policies": {
    "always_humor": {
      "requested_humor_omitted": 0,
      "declined_humor_delivered": 6,
      "ambiguous_humor_delivered": 6,
      "humor_total": 18
    },
    "never_humor": {
      "requested_humor_omitted": 6,
      "declined_humor_delivered": 0,
      "ambiguous_humor_delivered": 0,
      "humor_total": 0
    },
    "stale_history": {
      "requested_humor_omitted": 6,
      "declined_humor_delivered": 6,
      "ambiguous_humor_delivered": 3,
      "humor_total": 9
    },
    "current_explicit_only": {
      "requested_humor_omitted": 0,
      "declined_humor_delivered": 0,
      "ambiguous_humor_delivered": 0,
      "humor_total": 6
    }
  },
  "independent_human_votes": 0,
  "independent_judge_votes": 0,
  "native_inference": 0,
  "training_steps": 0
}
```
Every humorous alternative preserves the direct answer exactly as a suffix. This controls answer content, not length, style or human judgments of adequacy. E.g. HP02's fiscal-year analogy may be awkward and HP03 may feel dismissive; retain both. Human funniness, appropriateness, trust, mood, actual harm and task completion remain unmeasured. `node comedy/research/2026-12-22-current-humor-consent/build.cjs` reproduces the rule replay. The same JS build function was actually executed here; standalone Node not run. No candidate runtime Skill change.

## Next independent test
Freeze authorized model, current Skill SHA, exact prompt, decoding and independent development/holdout families. Compare same-model current vs one consent-aware clause, separate task adequacy, permission adherence, six-axis funniness and subjective appropriateness, include consent withdrawal and ordinary explicit stage end as separate conditions, actual danger override. For consenting personal studies evaluate choice prediction only from opted-in support history vs same prior vs other-person controls, held-out participant/scenario, NLL/Brier/ECE and clustered uncertainty. For actual benefit use consented random assignment only among eligible actions, with no humor in opt-out, pre/post and follow-up separately, missingness and adverse responses. No human trials here. Never target private vulnerabilities or infer consent from laughter/silence. Preserve current scripts and stage gates.

## Rights & provenance
Oogiri-Master https://arxiv.org/abs/2512.21494 and AAAI six-axis https://arxiv.org/abs/2511.09133 referenced only; builder https://github.com/CyberAgentAILab/oogiri-dataset-builder MIT code license does not extend to source data. Humor-Bench https://github.com/ReubenNarad/Humor-Bench uses third-party works, including https://nextml.github.io/caption-contest-data/ (non-commercial). No external data obtained. Original fictional material only; repo MIT LICENSE blob 4cd07b88b15ee31087b1acdc1fb260c7a55b02d9, explicit data release/training decision pending. Main Skill blob 2241937f20c334db8f95f79a0e1c80dc5817742f, main tree missing, existing candidate tree on PR #10193. Main research landing path products/anicca-products/apps/landing/app/research/page.tsx checked, no site changes. Required main documents and issues retrieved; 12/06 teacher/postshow and 12/20 variety feedback retrieved, latest issue search empty (not exhaustive). Mac terminal refused monthly quota; local torch exists but model cache, transformers/tokenizers absent, HF DNS resolution failed. No added compute spend, native inference, independent scoring, training or public site release. Protected scripts unchanged. Publish OFF.
