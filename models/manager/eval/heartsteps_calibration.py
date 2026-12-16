"""Cross-fitted calibration for precomputed HeartSteps V1 probability grids.

Offline research only. Assignment is the original randomized selection,
not corrected delivery. Recorded means at least one recorded step in the
next 30 minutes, including missing measurements in the negative class.
Use the calling benchmark to report missingness separately. The calibration
algorithm requires scikit-learn (tested on 1.8.0).
"""
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from itertools import product


@dataclass(frozen=True, slots=True)
class Decision:
    person: str
    index: int
    pre: int  # preceding 30 minutes: 0 missing, 1 zero steps, 2 positive
    assigned: int
    recorded: int


@dataclass(frozen=True, slots=True)
class Forecast:
    """Internal scoring result. Both pairs are ordered (no offer, offer)."""

    person: str
    index: int
    raw: tuple[float, float]
    adjusted: tuple[float, float]


def _band(positives: int, total: int) -> int:
    return min(4, 1 + 4 * positives // total)


def split(rows: Iterable[Decision]):
    """Return (decision, prior frequency band) pairs for calibration and testing."""
    grouped = defaultdict(dict)
    for row in rows:
        if (not isinstance(row, Decision) or type(row.person) is not str
                or not row.person or row.person != row.person.strip()
                or type(row.index) is not int or row.index < 0
                or type(row.pre) is not int or row.pre not in (0, 1, 2)
                or type(row.assigned) is not int or row.assigned not in (0, 1)
                or type(row.recorded) is not int or row.recorded not in (0, 1)):
            raise ValueError("invalid decision")
        if row.index in grouped[row.person]:
            raise ValueError("repeated decision")
        grouped[row.person][row.index] = row

    if len(grouped) < 2 or any(len(g) < 4 for g in grouped.values()):
        raise ValueError("need two people with at least two early decisions each")
    train, test = [], []
    for person in sorted(grouped):
        sequence = sorted(grouped[person].values(), key=lambda r: r.index)
        n = len(sequence) // 2
        positives = 0
        for i, row in enumerate(sequence[:n]):
            if i:
                train.append((row, _band(positives, i)))
            positives += row.recorded
        frozen = _band(positives, n)
        test.extend((row, frozen) for row in sequence[n:])
    return train, test


def calibrate(rows: Iterable[Decision],
              probabilities: Mapping[tuple[int, int, int], float]) -> list[Forecast]:
    """Use one isotonic map per held-out person, shared by both offer options.

    The keys are (history band 1..4, pre-decision state 0..2, assignment 0..1).
    The input grid must have been frozen without observing the test outcomes.
    """
    grid = dict(probabilities)
    if (set(grid) != set(product(range(1, 5), range(3), range(2)))
            or any(type(i) is not int for key in grid for i in key)
            or any(type(p) not in (int, float) or not 0 <= p <= 1 for p in grid.values())):
        raise ValueError("need a complete binary probability grid")
    train, test = split(rows)
    from sklearn.isotonic import IsotonicRegression

    by_person = defaultdict(list)
    for row, h in test:
        # Discard assignment and outcome before constructing either forecast.
        by_person[row.person].append((row.index, grid[h, row.pre, 0], grid[h, row.pre, 1]))

    result = []
    for person, requests in by_person.items():
        scores, labels = zip(*(
            (grid[h, r.pre, r.assigned], r.recorded)
            for r, h in train if r.person != person
        ))
        model = IsotonicRegression(increasing=True, out_of_bounds="clip").fit(scores, labels)
        adjusted = model.predict([p for _, a, b in requests for p in (a, b)])
        for i, (index, a, b) in enumerate(requests):
            pair = (float(adjusted[2*i]), float(adjusted[2*i+1]))
            result.append(Forecast(person, index, (a, b), pair))
    return result
