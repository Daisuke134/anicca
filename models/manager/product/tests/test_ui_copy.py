import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))
from models.manager.product.ui_copy import (UICopyGenerator, clean_intents, clean_locale,
                                              parse_strings)


def test_clean_locale_accepts_any_bcp47():
    assert clean_locale('ja-JP') == 'ja-JP'
    assert clean_locale('ko') == 'ko'
    assert clean_locale('zh_Hant_TW') == 'zh-Hant-TW'
    assert clean_locale('pt-BR') == 'pt-BR'


def test_clean_intents_rejects_bad_shapes():
    for bad in ([], ['../x'], [1], ['x' * 80], 'tab.home'):
        try:
            clean_intents(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)


def test_parse_strings_keeps_requested_only():
    raw = '{"strings":{"tab.home":"ホーム","extra":"x"}}'
    assert parse_strings(raw, ['tab.home', 'tab.share']) == {'tab.home': 'ホーム'}


def test_strings_generated_with_locale_and_cached_by_intent_locale_model():
    seen = []

    def complete(prompt):
        seen.append(prompt)
        body = json.loads(prompt)
        return json.dumps({'strings': {i: 'copy-' + i + '-' + body['locale'] for i in body['intents']}},
                          ensure_ascii=False)

    gen = UICopyGenerator('https://example.invalid', 'model-a', ttl=3600, complete=complete)
    first = gen.strings('ko-KR', ['tab.home', 'menu.about'])
    assert first == {'tab.home': 'copy-tab.home-ko-KR', 'menu.about': 'copy-menu.about-ko-KR'}
    assert len(seen) == 1
    # Same (intent, locale, model): served from cache.
    assert gen.strings('ko-KR', ['tab.home']) == {'tab.home': 'copy-tab.home-ko-KR'}
    assert len(seen) == 1
    # Different locale or model: regenerated.
    assert gen.strings('ja-JP', ['tab.home']) == {'tab.home': 'copy-tab.home-ja-JP'}
    assert len(seen) == 2
    gen2 = UICopyGenerator('https://example.invalid', 'model-b', ttl=3600, complete=complete)
    assert gen2.strings('ko-KR', ['tab.home']) == {'tab.home': 'copy-tab.home-ko-KR'}
    assert len(seen) == 3


def test_strings_none_when_model_fails():
    gen = UICopyGenerator('https://example.invalid', 'model-a', ttl=3600,
                          complete=lambda _: 'not json')
    assert gen.strings('ja', ['tab.home']) is None
