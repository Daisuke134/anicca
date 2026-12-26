"""Made-up posts and counts with known answers."""
import pytest

from models.manager.product.hands_on import DAILY, check_day, check_queue, read_queue

CALENDAR = '''| 媒体 | アカウント | 担当 | 予約数 |
| 日時 JST | 媒体 | アカウント | 担当 | 冒頭100字 | 予約ID |
|---|---|---|---|---|---|
| 12/24 08:15 | instagram | anicca.ios.jp | muse | 法句経 第5偈。怒りは | a |
| 12/24 09:15 | instagram | anicca.ios | muse | Good api for finding formats | b |
| 12/24 09:40 | instagram | anicca123456 | muse | Good api for finding formats | c |
| 12/24 10:00 | instagram | anicca123456 | muse | Life Manager. I&#x27;m building | d |
'''


def test_calendar_rows_are_read_and_headings_are_not():
    rows = read_queue(CALENDAR)
    assert len(rows) == 4 and rows[3]['opens'] == "Life Manager. I'm building"


def test_queue_counts_what_needs_a_look():
    assert check_queue(read_queue(CALENDAR)) == {
        'posts': 4, 'teaching_accounts': 2, 'open_with_a_teaching': 1,
        'same_words_on_several_accounts': 1, 'old_names': 1}


@pytest.mark.parametrize('words, teaches', [('Budapest trip', 0), ('Let go of it', 1), ('elderly care', 0), ('手放す', 1)])
def test_only_real_teaching_words_count(words, teaches):
    row = {'at': '', 'channel': 'x', 'account': 'a', 'opens': words}
    assert check_queue([row])['open_with_a_teaching'] == teaches


def test_people_who_wrote_come_first_and_every_kind_is_needed():
    d = check_day({}, 3, 1)
    assert not d['finished'] and d['next'] == 'answer 2 people' and len(d['left']) == 1 + len(DAILY)
    assert check_day(dict.fromkeys(DAILY, 1), 3, 3)['finished']


def test_growth_is_unknown_until_both_weeks_are_counted():
    assert check_day({}, 0, 0, 11, 10)['weekly_growth'] == .1
    assert check_day({}, 0, 0, 5)['weekly_growth'] is check_day({}, 0, 0, 5, 0)['weekly_growth'] is None


def test_impossible_counts_are_refused():
    for bad in ((1, 2), (-1, -1)):
        with pytest.raises(ValueError):
            check_day({}, *bad)
