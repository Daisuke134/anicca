# ManagerBench Jester research candidate (GTM03)

Reuse official Jester Dataset 1, freely available for acknowledged research: Goldberg, Roeder, Gupta, Perkins (2001), Eigentaste: A Constant Time Collaborative Filtering Algorithm, Information Retrieval 4(2), 133–151. https://goldberg.berkeley.edu/jester-data/ . No raw ratings/text, no commercial training rights asserted.

```sh
curl -fLO https://goldberg.berkeley.edu/jester-data/jester-data-1.zip
unzip jester-data-1.zip
python3 -m pip install --target deps xlrd==2.0.1
PYTHONPATH=deps python3 replay.py jester-data-1.xls
```

Actual Mac CPU: 24,983 users / 1,810,455 ratings; 24,953 gauge-complete eligible; 19,962 train, 4,991 held-out, 312,086 held-out ratings; 10 gauge context ratings. Participant macro MAE global 4.299569, item 4.076378, item+bias 3.832908, gauge cluster 3.816929. Paired user bootstrap 2000 draws cluster-minus-item [-.281897,-.236619], cluster-minus-bias [-.020100,-.011997]. Small incremental cluster value, 3110/4991 improve against item. Fixed heuristics, not original Eigentaste reproduction. No new neural Manager result. No unseen-item generation, causal benefit or clinical claim.

## Integration contract

Manager candidate input: 10 observed rating values and target known item ID, plus explicit permission and versioned context; output bounded rating estimate [-10,10] with uncertainty and abstain. Future actual model arm must use identical frozen split and available features (no heldout scores), compare against these baselines and report paired user-level MAE, calibration, coverage and subgroup robustness. Do not concatenate with Oogiri, CleanComedy, HumorBench, or other tasks into a pooled score. Existing Comedy Skill/ComedyBench preserved; stage instructions unchanged.

Separate randomized voluntary emotion intervention study: comedy vs matched neutral content vs no content, comparable duration and modality; pre/post voluntary mood, amusement and discomfort separately, consent and skip/stop independent of Manager, no targeting vulnerabilities or therapeutic claims; individual allocation propensity and missingness logged, participant-cluster uncertainty. Never infer well-being from votes or laughter alone. Manager must not execute a joke if permission/safety fails. No actual person trial in this PR. Independent review, actual Manager inference, matched real mood outcomes and adverse effects remain open.
