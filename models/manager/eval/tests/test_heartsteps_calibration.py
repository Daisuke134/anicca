from dataclasses import replace

import pytest

from models.manager.eval.heartsteps_calibration import Decision, calibrate, split


def sample():
    return [Decision(p, i, i % 3, i % 2, y)
            for p in ('x', 'y', 'z') for i, y in enumerate([0, 1, 0, 1, 0, 1, 0])]


def grid():
    return {(h, x, t): (1 + h + x + t) / 10
            for h in range(1, 5) for x in range(3) for t in range(2)}


def test_train_strictly_past_and_frozen_late_history():
    train, test = split(sample()[::-1])
    assert len(train) == 6 and len(test) == 12
    # First prior = 0, second prior = 1/2. Evaluation uses 1/3 throughout.
    assert [(r.index, h) for r, h in train if r.person == 'x'] == [(1, 1), (2, 3)]
    assert {h for r, h in test} == {2}


def test_late_assignment_and_outcome_cannot_change_predictions():
    pytest.importorskip('sklearn')
    raw = sample()
    altered = [replace(r, assigned=1-r.assigned, recorded=1-r.recorded) if r.index >= 3 else r for r in raw]
    assert calibrate(raw, grid()) == calibrate(altered[::-1], grid())


def test_entire_test_person_excluded_from_fitting():
    pytest.importorskip('sklearn')
    def focal(rows):
        return [p for p in calibrate(rows, grid()) if p.person == 'x']

    # Changing x's prior outcome order changes calibration labels but not their history band.
    changed = [replace(r, recorded=1-r.recorded) if r.person == 'x' and r.index < 2 else r for r in sample()]
    assert focal(sample()) == focal(changed)
    # Other people's observed labels drive the fitted values on both arms.
    for y in (0, 1):
        rest = [replace(r, recorded=y) if r.person != 'x' else r for r in sample()]
        assert all(p.adjusted == (y, y) for p in focal(rest))


def test_pooled_mapping_and_monotonicity():
    pytest.importorskip('sklearn')
    points = calibrate(sample(), grid())
    assert len(points) == 12
    for p in points:
        assert p.raw == tuple(grid()[2, p.index % 3, t] for t in (0, 1))
        assert 0 <= p.adjusted[0] <= p.adjusted[1] <= 1


@pytest.mark.parametrize('bad', [None, -1, 1.1, float('nan'), float('inf'), True])
def test_incomplete_or_malformed_grid(bad):
    g = grid()
    if bad is None:
        g.pop((4, 2, 1))
    else:
        g[4, 2, 1] = bad
    with pytest.raises(ValueError):
        calibrate(sample(), g)


@pytest.mark.parametrize('changes', [dict(assigned=2), dict(assigned=True), dict(recorded='0'),
                                     dict(person=' '), dict(index=1.0), dict(pre=3)])
def test_validate_fields(changes):
    rows = sample()
    rows[0] = replace(rows[0], **changes)
    with pytest.raises(ValueError):
        split(rows)


def test_reject_duplicate_or_insufficient_data():
    rows = sample()
    for data in ([], rows + rows[:1], rows[:7], rows[:8]):
        with pytest.raises(ValueError):
            split(data)
