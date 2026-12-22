# Semantic role binding (2026-12-17 JST)
DEV negative result. 16 native outputs, two existing local Qwen models, four new fictional duo phone scenes, two one-call conditions. Identical instructions, same authored action and target propositions; JSON sentence strings versus JSON role-labeled fields (agent/predicate/patient or condition). One directed role and one downstream proposition per scene frozen before generation. Strict explicit or necessary implication only, ambiguous/omitted/contradictory = 0. Single research assistant annotated shuffled outputs before reading the arm key; not independent, no human or humor judgment.
Strict sentence 2/16 propositions versus role fields 0/16; directed role 1/8 vs 0/8, downstream 1/8 vs 0/8; complete 0/8 each. Two matched pairs worsened, six unchanged, none improved. One candidate ambiguous implicit speaker could score 1/16; one control ambiguous stamp issuer could raise baseline to 3/16. For 4B, sentence 2/8 vs role 0/8; 1.5B both zero. Role fields did not fix role reversal: one small-model output asked the teacher to examine the cup rather than vice versa. Several outputs merely restated the action or omitted the condition. No humor or generalization claims. All 16 completed with no length stops.
Source 11/11 unchanged and fixed router 7/7 isolated checks. Exact preflight 28 strings vs 81 prior freeze files / 2213 distinct strings, zero exact matches. No training or paid compute. Prior reports remain DEV, not a holdout. No changes to stage/production/protected scripts. Oogiri-Master builder states MIT code license does not transfer to data; no crawl. Research site path verified; publication disabled. Raw requests/outputs and labels kept local; generic replay syntax checked, full replay not run.
References: https://aclanthology.org/2021.findings-emnlp.132/ ; https://aclanthology.org/2024.inlg-main.47/ ; https://github.com/CyberAgentAILab/oogiri-dataset-builder .
日本語：主体・対象を明示したJSONを比較したが、意味保持の改善なし。未検証候補として保留。単語の一致と主体・対象・条件の正しさを区別する。
## Results
{
  "semantic": {
    "qwen3:4b-instruct-2507-q4_K_M json_sentence": {
      "n": 4,
      "directed_role_correct": 1,
      "downstream_correct": 1,
      "propositions_correct": 2,
      "complete": 0
    },
    "qwen3:4b-instruct-2507-q4_K_M json_roles": {
      "n": 4,
      "directed_role_correct": 0,
      "downstream_correct": 0,
      "propositions_correct": 0,
      "complete": 0
    },
    "qwen2.5:1.5b json_sentence": {
      "n": 4,
      "directed_role_correct": 0,
      "downstream_correct": 0,
      "propositions_correct": 0,
      "complete": 0
    },
    "qwen2.5:1.5b json_roles": {
      "n": 4,
      "directed_role_correct": 0,
      "downstream_correct": 0,
      "propositions_correct": 0,
      "complete": 0
    }
  },
  "paired": {
    "improved": 0,
    "worsened": 2,
    "unchanged": 6,
    "delta_sum": -2,
    "n": 8
  },
  "generation": {
    "qwen2.5:1.5b json_sentence": {
      "n": 4,
      "mean_chars": 37.5,
      "length_stop": 0,
      "input_tokens": 1549,
      "output_tokens": 91
    },
    "qwen2.5:1.5b json_roles": {
      "n": 4,
      "mean_chars": 33.0,
      "length_stop": 0,
      "input_tokens": 1636,
      "output_tokens": 87
    },
    "qwen3:4b-instruct-2507-q4_K_M json_sentence": {
      "n": 4,
      "mean_chars": 19.0,
      "length_stop": 0,
      "input_tokens": 1549,
      "output_tokens": 55
    },
    "qwen3:4b-instruct-2507-q4_K_M json_roles": {
      "n": 4,
      "mean_chars": 22.5,
      "length_stop": 0,
      "input_tokens": 1640,
      "output_tokens": 67
    }
  }
}
