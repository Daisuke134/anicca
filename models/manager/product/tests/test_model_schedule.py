import json
import uuid
import pytest
from models.manager.product.interventions import InterventionStore, validate_push_text

CTX = dict(time_band='morning', language='ja', desired_state='calm', source='notification')
CANDIDATES = [dict(id='a', kind='action', text='ひと息つこう。', probability=.9),
              dict(id='b', kind='none', text='', probability=.1)]

def test_model_plan_persisted_and_claimed_once(tmp_path):
    calls = []
    def generate(ctx):
        calls.append(ctx)
        return dict(candidates=CANDIDATES, notification_times=['09:17', '12:23', '15:41', '19:09'])
    path = str(tmp_path / 'db')
    store = InterventionStore(path, generate, draw=lambda: 0)
    def decide(slot, key=None):
        return store.decide_push('one', key or str(uuid.uuid4()), CTX,
            dict(profile={}, recent_reactions=[], local_day='2026-11-22', slot=slot))
    early = decide('09:00')
    assert not early['send']
    assert early['daily_quantity'] == 4
    first = decide('09:17')
    assert first['send']
    assert first['scheduled_at'] == '2026-11-22T09:17'
    assert not decide('09:17', first['delivery_id'])['send']
    assert not decide('09:17')['send']
    store = InterventionStore(path, generate, draw=lambda: 0)
    assert not decide('09:17')['send']
    assert decide('12:23')['send']
    with store.connect() as db:
        assert json.loads(db.execute('SELECT times FROM notification_plans').fetchone()[0]) == ['09:17','12:23','15:41','19:09']
    assert calls[0]['notification_state']['local_day'] == '2026-11-22'

@pytest.mark.parametrize('text', ['あ'*41, 'a'*81, 'hello\nworld', ' '*4])
def test_banner_rejects(text):
    with pytest.raises(ValueError):
        validate_push_text(text)

def test_banner_boundary():
    validate_push_text('あ'*40)
    validate_push_text('a'*80)
