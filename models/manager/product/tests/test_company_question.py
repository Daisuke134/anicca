from datetime import date

import pytest

from models.manager.product.company_question import AREAS, pick, read_registry, report

TODAY = date(2026, 12, 25)
TABLE = '''
| # | Area | Current way | Last checked |
|---|---|---|---|
| 5 | X and distribution | posts | 2026-12-01 09:35 JST |
| 13 | Product onboarding | home \\| engage | 2026-12-07 07:5x JST |
| 35 | Fine-tuning | stack | 2026-12-12 |
'''


def test_reads_every_numbered_row_and_its_date():
    assert read_registry(TABLE) == {'X and distribution': date(2026, 12, 1),
                                    'Product onboarding': date(2026, 12, 7),
                                    'Fine-tuning': date(2026, 12, 12)}


def test_a_row_without_a_date_was_never_checked():
    assert read_registry('| 2 | Evals | x | UNKNOWN |') == {'Evals': None}


def test_an_area_nobody_ever_looked_at_comes_first():
    assert pick({}, TODAY)['area'] == next(iter(AREAS))


def test_then_the_area_that_waited_longest():
    done = {a: date(2026, 12, 24) for a in AREAS}
    done['languages'] = date(2026, 12, 3)
    assert pick(done, TODAY)['area'] == 'languages'
    assert pick(done, TODAY)['waited_days'] == 22


def test_no_question_twice_in_one_day():
    done = {a: TODAY for a in AREAS}
    assert pick(done, TODAY) is None


def test_every_question_can_be_answered_with_a_number():
    for area, (question, number) in AREAS.items():
        assert question.endswith('?') and number, area


def test_an_answer_counts_only_with_a_source_a_number_and_a_change():
    line = {'date': '2026-12-24', 'area': 'practice', 'source': 'https://example.org', 'number': 'UNKNOWN: not sent', 'change': 'PR'}
    good = report('', [line], TODAY)
    assert good['answered']['practice'] == '2026-12-24'
    for missing in ('source', 'number', 'change'):
        bad = report('', [{**line, missing: ''}], TODAY)
        assert 'practice' not in bad['answered'] and bad['incomplete'] == 1


def test_says_when_the_loop_has_stopped():
    out = report(TABLE, [], TODAY)
    assert out['registry_last_checked'] == '2026-12-12' and out['stopped_days'] == 13
    assert out['stopped'] is True
    line = {'date': '2026-12-25', 'area': 'practice', 'source': 's', 'number': '1', 'change': 'c'}
    assert report(TABLE, [line], TODAY)['stopped'] is False


def test_unknown_area_or_future_date_is_an_error():
    line = {'date': '2026-12-24', 'area': 'practise', 'source': 's', 'number': '1', 'change': 'c'}
    with pytest.raises(ValueError):
        report('', [line], TODAY)
    with pytest.raises(ValueError):
        report('', [{**line, 'area': 'practice', 'date': '2026-12-26'}], TODAY)
