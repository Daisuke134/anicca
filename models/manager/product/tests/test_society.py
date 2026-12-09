import json
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


def _app(tmp_path, society):
    from models.manager.product.http_api import router
    from models.manager.product.interventions import InterventionStore
    async def auth(request):
        return 'fixture-subject'
    store = InterventionStore(str(tmp_path / 'fixture.db'),
                              lambda _: [{'id': 'a', 'kind': 'none', 'text': '', 'probability': 1.0}],
                              draw=lambda: 0.1)
    app = FastAPI()
    app.include_router(router(store, auth, b'x' * 32, society=society))
    return TestClient(app)


def _twelve():
    from models.manager.product.interventions import SocietySim
    return [{'who': SocietySim.ARCHETYPES[i], 'says': 'reaction %d' % i} for i in range(12)]


def test_society_returns_twelve_labeled_experimental(tmp_path):
    class Society:
        model = 'fixture-society'
        def __call__(self, message, context):
            assert message == 'I will run tomorrow'
            assert 'name' not in context and 'goal_text' not in context
            return _twelve()
    r = _app(tmp_path, Society()).post('/manager/society', json={
        'message': 'I will run tomorrow', 'context': {'lang': 'en', 'name': 'secret', 'goal_text': 'x'}})
    assert r.status_code == 200
    body = r.json()
    assert len(body['people']) == 12
    assert body['experimental'] is True and body['validated'] is False


def test_society_requires_message_and_fails_closed(tmp_path):
    assert _app(tmp_path, None).post('/manager/society', json={'message': 'hi'}).status_code == 503
    class Broken:
        def __call__(self, message, context):
            raise OSError('down')
    client = _app(tmp_path, Broken())
    assert client.post('/manager/society', json={'message': 'hi'}).status_code == 503
    assert client.post('/manager/society', json={'message': '  '}).status_code == 422
    assert client.post('/manager/society', json={}).status_code == 422


def test_society_parse_accepts_exactly_twelve_strings():
    from models.manager.product.interventions import SocietySim
    out = SocietySim.parse('Here: ' + json.dumps(['r%d' % i for i in range(12)]))
    assert [p['says'] for p in out][:2] == ['r0', 'r1'] and len(out) == 12


@pytest.mark.parametrize('text', ['no list', '[1,2,3]', json.dumps(['a'] * 11),
                                  json.dumps(['a'] * 12 + ['b']), json.dumps(['a'] * 11 + ['']),
                                  '[not json]'])
def test_society_parse_rejects_bad_output(text):
    from models.manager.product.interventions import SocietySim
    with pytest.raises(OSError):
        SocietySim.parse(text)
