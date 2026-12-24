"""R-07: audit transfer to excluded study families on the pinned Psych-101 dev set.

Run: python -m models.manager.eval.psych101_study_holdout (scikit-learn 1.8.0).
Compare the fixed history ranker with itself retrained without the target
study, plus the last visible choice. No tuning. This is an exploratory
diagnostic on reused development cases, not a sealed promotion test.
"""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path

from .psych101_choice_bench import CHOICE_RE, ChoiceCase, _norm, cases_from_rows, fetch_sample_rows
from .psych101_history_model import fit, predict, split_rows, verify_sample


def family(case: ChoiceCase) -> str:
    """Keep sibling experiments together, including both Frey 2017 directories."""
    directory = case.experiment.split('/')[0]
    if not directory:
        raise ValueError('missing study directory')
    return 'frey2017' if directory.startswith('frey2017') else directory


def _comparison(groups):
    import numpy as np

    # Columns use the same cases in the same order. Resample whole families
    # and preserve this pairing, never individual arms or rows independently.
    columns = ['same_studies_allowed', 'study_blocked', 'last_choice_repeat']
    means = np.array([np.mean(rows, axis=0) for rows in groups])
    delta = means[:, 1] - means[:, 2]
    rng = np.random.default_rng(1214)
    draws = rng.choice(delta, size=(20000, len(groups)), replace=True).mean(axis=1)
    return {
        'hits': dict(zip(columns, np.concatenate(groups).sum(axis=0).tolist())),
        'macro_accuracy': dict(zip(columns, means.mean(axis=0).round(5).tolist())),
        'macro_delta_95pct': np.quantile(draws, [.025, .975]).round(6).tolist(),
        'bootstrap_family_repeats': len(draws), 'bootstrap_seed': 1214,
        'group_wins_ties_losses_vs_repeat': [
            int((delta > 0).sum()), int((delta == 0).sum()), int((delta < 0).sum()),
        ],
    }


def evaluate(dev: list[ChoiceCase], test: list[ChoiceCase], fit_fn=fit, predict_fn=predict):
    """Return aggregate counts only. Never publish prompts or participant IDs."""
    if not dev or not test or any(c.is_synthetic for c in dev + test):
        raise ValueError('expected two nonempty real samples')
    if {c.participant for c in dev} & {c.participant for c in test}:
        raise ValueError('shared participant')
    if {_norm(c.context) for c in dev} & {_norm(c.context) for c in test}:
        raise ValueError('shared context')

    folds = defaultdict(list)
    for case in test:
        folds[family(case)].append(case)
    if len(folds) < 2:
        raise ValueError('need at least two test families')
    full = fit_fn(dev)
    tasks, groups = {}, []
    for key, held in sorted(folds.items()):
        train = [c for c in dev if family(c) != key]
        if not train:
            raise ValueError('empty training fold')
        model = full if len(train) == len(dev) else fit_fn(train)
        rows = []
        for case in held:
            history = [_norm(v) for v in CHOICE_RE.findall(case.context)]
            gold = _norm(case.gold_choice)
            ordinary = int(_norm(predict_fn(full, case.context)) == gold)
            blocked = int(_norm(predict_fn(model, case.context)) == gold)
            repeat = int(history[-1] == gold)
            row = tasks.setdefault(case.experiment, {
                'n': 0, 'full': 0, 'held': 0, 'repeat': 0, 'held_only': 0,
                'repeat_only': 0, 'novel': 0, 'training': len(train),
            })
            row['n'] += 1
            row['full'] += ordinary
            row['held'] += blocked
            row['repeat'] += repeat
            row['held_only'] += int(blocked > repeat)
            row['repeat_only'] += int(repeat > blocked)
            row['novel'] += int(gold not in history)
            rows.append((ordinary, blocked, repeat))
        groups.append(rows)
    return {
        'n': len(test), 'train': len(dev), 'n_groups': len(groups),
        'by_task': tasks, **_comparison(groups),
    }


def run():
    import sklearn

    rows, provenance = fetch_sample_rows()
    verify_sample(provenance)
    test = cases_from_rows(rows, n=500, seed=0)
    results = evaluate(split_rows(rows, test), test)
    ref_path = Path(__file__).parent / 'results/psych101_history_2026-12-14.json'
    previous = json.loads(ref_path.read_text())['by_experiment']
    replicated = {k: {'n': v['n'], 'hits': v['full'], 'repeat_hits': v['repeat']}
                  for k, v in results['by_task'].items()}
    if previous != replicated:
        raise ValueError('could not reproduce the original history and baseline results')
    return {
        'suite': 'real_psych101_500', 'arm': 'history_extra_trees_v1_study_holdout',
        'scope': 'Reused development rows, not sealed. No LLM, human benefit or causal claim.',
        'protocol': 'Exclude the target experiment directory, joining frey2017*. '
                    'Weight families equally for macro scores. Paired family bootstrap of '
                    'study_blocked minus last_choice_repeat. Small exploratory sample.',
        'sample_sha256': provenance['sampled_bytes_sha256'], 'sklearn': sklearn.__version__,
        **results,
    }


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, sort_keys=True))
