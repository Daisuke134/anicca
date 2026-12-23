# Personal versus other-person humor history — Jester research-only transfer diagnostic
2026-12-22. PARTIAL / NO PROMOTION. Related #10153, #10150. This is historical numerical human rating prediction, not native comedy generation, a prospective intervention, or observed laughter.
## Data and rights
Goldberg, Roeder, Gupta, Perkins (2001), Eigentaste: A Constant Time Collaborative Filtering Algorithm, Information Retrieval 4(2), 133–151. Primary research-use notice: https://github.com/BerkeleyAutomation/Jester-Frontend/blob/master/dataset/index.html . Derived CSV mirror and exact blob/ranges in receipt; primary XLS equivalence not independently established. No joke text, per-user rows or trained parameters committed. Research-only; product/commercial rights and consent for new use not inferred. No crawl, no external posting.
## Method/model card
Ten ridge regressions, 10 gauge inputs, 10 target item IDs 21–30. Fit on source rows 1–1200 only; next 400 rows used for within-run person-disjoint retrospective evaluation. Complete gauge, >=2 observed query items; 8 exclusions, no exact duplicate full rows. Fixed lambda=10, temperature=4, seed 20261222; support 0/1/5/10 in fixed gauge order; missing support contribution zero. Same fitted model for actual and cyclically deranged other-person support. No donor query values used. Compare pair-frequency prior, support-zero model, self, other. Rating differences mapped through sigmoid, observed rating ties excluded, not direct forced-choice labels. 1000 recipient bootstrap draws conditional on fixed training/donor; donor dependence and shared item effects not captured fully. No ECE or prospective temporal inference.
## Actual results
1195 training and 397 evaluation rows; 3494 query ratings, 14177 non-tied comparisons, 163 ties. No donor fixed points.
|Condition|NLL|Brier|Accuracy|RMSE|
|---|---:|---:|---:|---:|
|Empirical global|.657405|.232498|.618043|NA|
|Zero support|.657030|.232339|.618043|4.918064|
|Self 1|.657521|.232577|.616915|4.835644|
|Self 5|.655903|.231801|.616633|4.735973|
|Self 10|.652502|.230247|.621076|4.583806|
|Other 10|.664110|.235560|.607110|5.279839|
Self 10 versus zero-support NLL lift .004528, conditional 95% bootstrap interval [-.000239,.008984]; versus empirical global .004904 CI [-.000624,.010538]; versus other 10 .011608 CI [.004769,.018620]. Absolute rating prediction improved descriptively, but preference lift over global inconclusive. Other-person history worsens prediction in this slice. No selection or tuning on this test; earlier project-wide exposure cannot be ruled out; no unseen jokes. Fixed support order, complete-gauge selection, mirror provenance, fixed temperature and donor dependence are limitations.
## Execution
Actual JS fit/inference and deterministic rerun equality. Serialized checkpoint reloaded in JS. Local numeric checkpoint reconstructed from executed output and parsed in Python with 10x10 finite weights and synthetic reload forward, SHA256 5ec01c2607e665e4b71f076b0cb6dc1d9b3f632f396d9193951395f4ff5c15ce. Not a pretrained LLM or SFT/DPO. No model redistribution. CLI recipe evaluate.cjs takes first 1600 source rows and a local checkpoint output path; independent Node CLI not executed. No extra paid compute.
## Skill candidate
Use personal support only with consent; compare identical global model with actual vs other-person histories and no history. Fall back to global if uncertain, no history, or opt-out. Keep stage constraints and actual safety exceptions; don't personalize from private disclosures or override stage role/cue. This result is candidate evidence, not a performance-qualified recipe. Stage/Voice/live generation, new independent human labels, actual intervention outcome all NOT_MEASURED.
## Next
Pre-register fresh source rows and unseen item families, verify source rights and exact primary data, fit calibration on separate dev, report ECE, repeated donor assignments and multiway uncertainty. Native Japanese generation/Skill ablation remains blocked. Public research site not changed; internal draft only; no release/license claim for weights. Source code is original analysis; release license remains subject to repo policy.
