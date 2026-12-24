import json
from dataclasses import replace

import pytest

from models.manager.eval.psych101_choice_bench import ChoiceCase
from models.manager.eval.psych101_study_holdout import evaluate, family


def example(exp, i):
    return ChoiceCase(f'case-{i}', exp, f'person-{i}', f'context-{i} <<a>>', 'b', 'a', 2)


def test_family_split_keeps_sibling_experiments_out_of_fit_and_hides_ids():
    pytest.importorskip('numpy')
    dev = [example('frey2017risk/exp1.csv', 1), example('other/a.csv', 2)]
    test = [example('frey2017cct/exp1.csv', 3), example('other/b.csv', 4),
            example('other/c.csv', 5), example('new/exp1.csv', 6)]
    assert family(test[0]) == family(dev[0])
    fits = []

    def fit(train):
        fits.append({c.experiment for c in train})
        return len(fits)

    # Same-study model is fit once, then reused for the already novel study.
    out = evaluate(dev, test, fit, lambda model, _: 'b' if model == 1 else 'a')
    assert fits == [{'frey2017risk/exp1.csv', 'other/a.csv'}, {'other/a.csv'}, {'frey2017risk/exp1.csv'}]
    assert out['hits']['study_blocked'] == 1
    assert out['macro_accuracy']['study_blocked'] == pytest.approx(1/3, abs=1e-5)
    assert out['by_task']['other/b.csv']['training'] == 1
    for token in ['person-', 'context-']:
        assert token not in json.dumps(out)


@pytest.mark.parametrize('field', ['participant', 'context', 'is_synthetic'])
def test_refuses_overlap_or_synthetic_data_before_fit(field):
    a, b = example('task1/x', 1), example('task2/y', 2)
    b = replace(b, **{field: True if field == 'is_synthetic' else getattr(a, field)})
    with pytest.raises(ValueError):
        evaluate([a], [b], lambda _: pytest.fail('fit called'), None)
