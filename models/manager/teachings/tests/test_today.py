from datetime import date, timedelta

import pytest

from models.manager.teachings import _index, today


def test_every_word_in_the_app_points_to_a_sutta_we_hold():
    held = {r[0] for r in _index().execute('SELECT DISTINCT uid FROM p')}
    assert [w['id'] for w in today.words() if today.uid(w['ref']) not in held] == []


def test_all_languages_get_the_same_teaching_on_the_same_day():
    day = date(2026, 12, 28)
    briefs = [today.brief(day, lang) for lang in today.LANGS]
    assert len({b['teaching_id'] for b in briefs}) == 1 and len({b['words'] for b in briefs}) == len(today.LANGS)
    assert all(b['source_excerpt'] and b['practice'] for b in briefs)


def test_a_week_keeps_its_theme_and_five_weeks_use_every_teaching_once():
    start = date(2026, 12, 28)
    assert start.weekday() == 0
    days = [today.brief(start + timedelta(n), 'en') for n in range(35)]
    assert all(len({d['theme'] for d in days[w:w + 7]}) == 1 for w in range(0, 35, 7))
    assert len({d['teaching_id'] for d in days}) == 35


@pytest.mark.parametrize('post,count', [
    ({'teaching_id': 'worry-2', 'lang': 'ja', 'text': '二本目の矢は、抜いてもいい。SN 36.6・意訳'}, 0),
    ({'teaching_id': 'worry-2', 'lang': 'ja', 'text': '二本目の矢は、抜いてもいい。'}, 1),
    ({'teaching_id': 'worry-2', 'lang': 'en', 'text': 'The Buddha said: pull out the second arrow. SN 36.6'}, 1),
    ({'lang': 'ja', 'text': '今日の私は最高'}, 1),
])
def test_a_post_needs_the_teaching_its_source_and_honest_wording(post, count):
    assert len(today.problems(post)) == count


def test_dhammapada_may_be_shown_the_way_the_slides_already_do():
    word = next(w for w in today.words() if w['ref'] == 'Dhp 277')
    for text in ('法句経 第277偈・意訳', 'Dhammapada 277 · paraphrase'):
        assert today.problems({'teaching_id': word['id'], 'lang': 'ja', 'text': text}) == []
    assert today.problems({'teaching_id': word['id'], 'lang': 'ja', 'text': '法句経 第27偈'}) != []
