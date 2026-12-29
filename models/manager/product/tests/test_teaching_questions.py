"""Regression inputs from anicca-ops #5304. No model calls."""
import io
import json
from unittest.mock import patch

import pytest

from models.manager.product.duet import delivery, prepare
from models.manager.product.interventions import ChatCompanion


@pytest.mark.parametrize('message', [
    '「実体がない」って何？', '物はあるのに、なぜ「空」？', '諸行無常って何？', '死んだらどうなる？',
])
def test_typed_teaching_candidates(message):
    user, context, typed = prepare({'message': message}, {'lang': 'ja', 'intervention_channel': 'chat'}, None)
    forecast = dict(state='ordinary', silence=0, a='候補その一', a_help=4, a_risk=0,
                    b='候補その二', b_help=2, b_risk=0)
    response = {'choices': [{'message': {'content': json.dumps(forecast)}}]}
    with patch('urllib.request.urlopen', return_value=io.BytesIO(json.dumps(response).encode())) as request:
        raw = ChatCompanion('https://example.invalid', 'fixture')(user, context)
    result = delivery(raw, context['duet_style'], typed, 'fixture', context['duet_scene'])
    assert result['reply'] == forecast['a']
    system = json.loads(request.call_args.args[0].data)['messages'][0]['content']
    assert 'both a and b must first define' in system
    assert 'general question about death alone' in system
    assert 'urgent local help for danger' in system
