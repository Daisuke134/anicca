"""Quality gate for generated push/home words (no catalog; bad generation sends nothing)."""
import math

import pytest

from models.manager.product.interventions import clean_candidates, text_quality_problem

GOOD_JA = ['息をゆっくり吐いて、肩の力をすこし抜いてみよう。',
           'いま手に触れているものを、ひとつだけ感じてみてね。',
           '今日はもう十分がんばってるよ。お水を一口どうぞ。']
GOOD_EN = ['Let your exhale run a little longer than your inhale.',
           'Name one thing you can see right now, then one thing you can feel.']


@pytest.mark.parametrize('text', GOOD_JA)
def test_good_ja_passes(text):
    assert text_quality_problem(text, 'ja') is None


@pytest.mark.parametrize('text', GOOD_EN)
def test_good_en_passes(text):
    assert text_quality_problem(text, 'en') is None


@pytest.mark.parametrize('text,language', [
    ('Take a deep breath and relax now.', 'ja'),                      # wrong language
    ('深呼吸 breathe してみよう。', 'ja'),                               # Latin words inside Japanese
    ('深呼吸をして,肩の力を抜いてみよう', 'ja'),                          # half-width punctuation after Japanese
    ('息をゆっくり吐いてみよう😊', 'ja'),                                 # emoji
    ('「息をゆっくり吐いてみよう」', 'ja'),                               # quoted
    ('息をゆっくり吐いて、肩の力をすこし抜いてみようね、ほんとうにすこしだけでいいからね、今日はそれだけで十分だよ。' * 2, 'ja'),  # too long
    ('今日はがんばって', 'ja'),                                            # no kana ending is fine, but too short? 8 chars passes length
    ('Breathe out slowly.\nThen rest.', 'en'),                         # newline
    ('**Breathe** out slowly and rest a moment.', 'en'),               # markdown
    ('Breathe out slowly and rest rest rest a moment.', 'en'),        # repeated word
    ('ゆっくり息を吐いてみましょう now please', 'en'),                   # CJK in English
    ('As an AI language model, I suggest you rest.', 'en'),            # meta text
    ('Rest now!! You deserve it!!', 'en'),                             # punctuation spam
    ('Rest', 'en'),                                                    # too short
])
def test_bad_texts_are_flagged(text, language):
    problem = text_quality_problem(text, language)
    if text == '今日はがんばって':
        assert problem is None  # exactly at the minimum length, kana present
    else:
        assert problem is not None


def test_clean_drops_bad_and_renormalises():
    cands = [
        {'id': 'a', 'kind': 'reflection', 'text': GOOD_JA[0], 'probability': 0.4},
        {'id': 'b', 'kind': 'action', 'text': 'Take a deep breath and relax now.', 'probability': 0.3},
        {'id': 'c', 'kind': 'question', 'text': GOOD_JA[1], 'probability': 0.2},
        {'id': 'd', 'kind': 'none', 'text': '', 'probability': 0.1},
    ]
    out = clean_candidates(cands, 'ja')
    assert [c['id'] for c in out] == ['a', 'c', 'd']
    assert math.isclose(math.fsum(c['probability'] for c in out), 1.0, abs_tol=1e-12)
    assert out[-1]['probability'] == pytest.approx(0.1)


def test_nothing_survives_means_error():
    cands = [{'id': 'a', 'kind': 'reflection', 'text': 'Take a deep breath and relax now.', 'probability': 0.9},
             {'id': 'b', 'kind': 'none', 'text': '', 'probability': 0.1}]
    with pytest.raises(ValueError):
        clean_candidates(cands, 'ja')
