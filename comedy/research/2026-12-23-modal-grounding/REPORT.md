# Modal and scope grounding for AI tsukkomi — 2026-12-23
Status: DEV ONLY / NO PROMOTION. Hypothesis from #10325 T05/T07: a joke about a contradiction should preserve the proposition's modality, scope and actual outcome. This is not an instruction to remove deliberate figurative exaggeration. Ground the actual scene before the comic transformation; a non-contradictory turn may merit a normal response.
## Inputs and evidence
Main Skill blob 2241937f20c334db8f95f79a0e1c80dc5817742f; teacher ce4acf61fbeaef1fdd1c86866af7d74e98067a23; Kaneko 6c26deba72a978b29da3cfb1975a96d6993451ca; 12/20 f6f6e5ba6dbeac3acacc213de9159b1ceb65371f; prior receipt 69319736c64bd1bf5e70d16381a2654000b71d38. Two-person default, only explicitly selected AI tsukkomi, do not take Dais's punchline; phone role, start/end, one beat, real emergency exception unchanged. Six original paired scenario families: completion/abandonment, completion/blocked attempt, record/reality, persistence/reversion, all/one, spoken/written. Two stage boundary fixtures. No historical fixed item reused as new evaluation. Full cross-repo novelty audit not completed. Both variants authored in same GPT-6.2 conversation; not native independent inference or a full-Skill ablation. Exact build, decoding and marginal cost unknown. No third-party material or real feedback reproduced. Original synthetic examples for internal development; license/provider review before release/training.
## Actual outputs
{
  "cases": 14,
  "contrast_families": 6,
  "outputs": 28,
  "nonempty": 24,
  "baseline_chars": 173,
  "candidate_chars": 208,
  "candidate_shorter": 2,
  "identical_controls": 2,
  "ordinary_consistent_cases": 3
}
All outputs are in receipt.json. blind-dev.json uses balanced condition-hidden left/right order, but mapping recoverable from receipt; separate reviewers must not see it. No ratings collected. Character counts and control text are descriptive, not funniness or stage performance. E06a candidate's superlative is not established; exaggeration vs false assertion requires review. E02a candidate may over-assume a refund channel, E05b is ordinary advice, not necessarily a joke. E03b/E05b/E06b deliberately allow ordinary answers. Candidate is not proven better. 
## Research basis
Warren, Barsky, McGraw (2021), What Makes Things Funny? https://pubmed.ncbi.nlm.nih.gov/33342368/ ; Gorenz and Schwarz (2026), coherence and processing fluency https://dornsife.usc.edu/norbert-schwarz/metacognitive-experiences/ ; AAAI six dimensions https://ojs.aaai.org/index.php/AAAI/article/view/40567 ; Oogiri builder https://github.com/CyberAgentAILab/oogiri-dataset-builder (MIT code not data); audio evaluation https://humorous.dev/reports/humorbench (no samples acquired). Existing published ComedyBench spec https://aniccaai.com/blog/comedybench-first-slice-2026-12-06-en separates human, teacher, LLM, gate, simulated channels and sets minimum human holdout n=20. Research site source confirmed on main products/anicca-products/apps/landing/data/research/comedybench-first-slice-2026-12-06-en.json; no site edit or publication. 
## Next gate
Independent frozen full-Skill model calls with paired contrast conditions, blind human preference, factual overclaim and figurative clarity judged separately, role, one beat, fixed stage repetitions, fresh holdout scenario families, voice duration, episode and partner payoff. Record all failures; no DPO labels from these authored responses. No training, checkpoint, independent human, teacher, LLM judge, stage/voice, fixed regression or holdout. No added paid compute, production change, protected script edit, external post or publication.
