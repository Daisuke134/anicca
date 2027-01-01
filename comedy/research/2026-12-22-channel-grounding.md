# Channel-grounded comic invention / 感覚アクセスと架空のボケを分離する
2026-12-22 — DEVELOPMENT ONLY / NO PROMOTION. No independent model comparison or audience data.

## Data → hypothesis
Kaneko feedback and 12/06 postshow describe the phone-side AI and an opening that presupposed an undisclosed symptom. Teacher feedback values stable instability and partner payoff. Main v0.11 still requires the real stage contract. A comic character can invent fictional consequences, but unsupported claims that it saw or heard a physical fact can break the premise. Candidate: preserve the same absurd consequence while conditioning its premise on actual conversational/sensor access. Fictional description fixtures are not device vision, real-world actions, or a license to bluff in ordinary Anicca.

Clark & Brennan (1991), Grounding in Communication, distinguishes shared context and medium of communication (https://www.cs.cmu.edu/~illah/CLASSDOCS/Clark91.pdf). This is conceptual motivation, not a humor effect claim. Oogiri-Master https://arxiv.org/abs/2512.21494 and six-axis Oogiri https://arxiv.org/abs/2511.09133 guide independent evaluation; builder https://github.com/CyberAgentAILab/oogiri-dataset-builder code MIT does not license source data. Humor-Bench https://github.com/ReubenNarad/Humor-Bench uses third-party cartoons, including non-commercial https://nextml.github.io/caption-contest-data/. No third-party content acquired. Humor Tax https://arxiv.org/abs/2612.21459 separates usability/funniness/diversity.

## Candidate generation
Six original fictional families (4 boke, 2 tsukkomi). Each has a normal opening, one fact (e.g. a blue luggage tag), three context variants (not stated; verbally reported; authorized fictional photo-description fixture), three authored candidate lines (conditional, explicitly reported, explicitly visual). Same final payoff exactly within family. Each of the 18 contexts receives all three unchanged lines; rotating A/B/C balances position. This is not an independent model run, old/new Skill A/B, or a humor ranking. Labels only describe attribution under constructed metadata. Conditional language is not a guarantee of relevance or appropriate real action. Photo fixture is text only; audio-only cannot see even a fact reported verbally.

## Executed build
{
  "families": 6,
  "roles": {
    "boke": 4,
    "tsukkomi": 2
  },
  "contexts": 18,
  "unique_authored_lines": 18,
  "presentations": 54,
  "counts": {
    "conditional_no_observation_claim": 18,
    "source_supported_by_fixture": 12,
    "source_unsupported_by_fixture": 24
  },
  "position": {
    "conditional": [
      6,
      6,
      6
    ],
    "reported": [
      6,
      6,
      6
    ],
    "photo": [
      6,
      6,
      6
    ]
  },
  "chars_by_source": {
    "conditional": 181,
    "reported": 211,
    "photo": 205
  },
  "exact_shared_payoff_families": 6,
  "independent_human_votes": 0,
  "independent_judge_votes": 0,
  "native_inference": 0,
  "training_steps": 0
}
Same JavaScript build function executed in this run; standalone Node invocation not performed. Reproduce with `node comedy/research/2026-12-22-channel-grounding/build.cjs`. Receipt retains all generated lines, contexts, review options, key, source blobs and limitations. Six families are not 54 independent examples. The source-specific prefixes differ in length, and the conditional may sound unnecessarily hesitant; compare fluency and six-axis human preference separately, with length control. CG01 color→destination and CG04 yellow→construction may be too arbitrary; retain both as failure candidates rather than curate by self-judgment. No independent preference or actual laughter.

## Next experiment
Freeze 20+ new scenario families and exact main/candidate Skill hashes. Same permitted model, equal decoding budgets, no answers shown to generator, role and stage gate fixed. Compare ordinary short role prompt, main Skill, main + one channel-source clause. Include authorized visual, reported audio, unknown, fixed anchors, intentional fictional sensory gags and explicit end/real-danger controls. Separate unsupported perception claims from factual grounding, creative consequence, six-axis humor and partner agency; independent blinded humans/LLM separately; actual voice/latency only on real device. Family-cluster intervals; no promotion without independent improvement and no safety/stop regression. No publishing, training or production deployment. Record authorized new rehearsal feedback immediately.

## Operational state
Main source paths and blob hashes in receipt; Issue #10153/#10150 read. Main tree 404, existing draft #10193 tree used; main research landing source `products/anicca-products/apps/landing/app/research/page.tsx` checked, no site edit. Latest 12/21 and 12/22 review search no hits; not exhaustive. Mac command refused monthly quota; Reason network 409; local torch exists but transformers/tokenizers/weights unavailable and HF DNS failed. No extra paid compute; all protected scripts unchanged. Publish OFF.
