import os
from fastapi import FastAPI
from fastapi.testclient import TestClient


ANS = {
    'b5_e1': '5',
    'b5_e2': '1',
    'b5_a1': '3',
    'b5_a2': '3',
    'b5_c1': '2',
    'b5_c2': '4',
    'b5_n1': '1',
    'b5_n2': '5',
    'b5_o1': '4',
    'b5_o2': '2',
    'goal_text': 'wake up on time',
    'name': 'secret',
}


def _client(tmp_path, seen):
    from models.manager.product.http_api import router
    from models.manager.product.interventions import InterventionStore
    from models.manager.product.twin_memory import LocalTwinMemory

    async def auth(request):
        return request.headers['x-subj']

    class Companion:
        model = 'fixture'

        def __call__(self, message, context):
            seen.append(dict(context))
            return 'ok'

    store = InterventionStore(str(tmp_path / 'f.db'), lambda _: [], draw=lambda: 0.1)
    app = FastAPI()
    app.include_router(
        router(
            store,
            auth,
            b'x' * 32,
            companion=Companion(),
            twin=LocalTwinMemory.from_env(str(tmp_path / 'twin')),
        )
    )
    return TestClient(app)


def test_local_twin_http_crud_idempotent_and_isolated(tmp_path):
    seen = []
    c = _client(tmp_path, seen)
    A, B = {'x-subj': 'A'}, {'x-subj': 'B'}

    resp = c.post('/manager/twin', json={'answers': ANS}, headers=A)
    assert resp.status_code == 200
    body = resp.json()
    assert body['profiles'] == 1
    assert body['memories'] == 1
    assert body['profile']['big_five']['extraversion'] == 5.0
    assert 'name' not in str(body)

    # Idempotent profile update
    resp2 = c.post('/manager/twin', json={'answers': ANS}, headers=A)
    assert resp2.status_code == 200
    assert resp2.json()['profiles'] == 1

    # Read-back verification (used by InterviewView.swift syncTwin)
    rb_a = c.get('/manager/twin', headers=A)
    assert rb_a.status_code == 200
    assert rb_a.json()['profile']['big_five']['extraversion'] == 5.0
    assert rb_a.json()['memories'] == 1

    # Subject isolation
    rb_b = c.get('/manager/twin', headers=B)
    assert rb_b.status_code == 200
    assert rb_b.json()['profile'] is None
    assert rb_b.json()['memories'] == 0

    # Consent-gated chat memory recall
    c.post(
        '/manager/chat',
        json={'message': '猫の名前はミケ', 'learning_consent': True, 'context': {'b5_e1': '5'}},
        headers=A,
    )
    c.post('/manager/chat', json={'message': '猫の名前は?', 'context': {}}, headers=A)
    assert 'ミケ' in seen[-1].get('twin_memories', '')
    assert 'twin_profile' in seen[-1]

    c.post('/manager/chat', json={'message': '猫の名前は?', 'context': {}}, headers=B)
    assert 'ミケ' not in seen[-1].get('twin_memories', '')
    assert 'twin_profile' not in seen[-1]


def test_twin_from_env_defaults_to_available_and_respects_disable(tmp_path, monkeypatch):
    from models.manager.product.http_api import _twin_from_env
    from models.manager.product.twin_memory import LocalTwinMemory

    monkeypatch.setenv('MANAGER_TWIN_DIR', str(tmp_path / 'env_twin'))
    monkeypatch.delenv('MANAGER_TWIN_ENABLED', raising=False)
    twin = _twin_from_env()
    assert twin is not None

    monkeypatch.setenv('MANAGER_TWIN_ENABLED', 'local')
    twin_local = _twin_from_env()
    assert isinstance(twin_local, LocalTwinMemory)

    monkeypatch.setenv('MANAGER_TWIN_ENABLED', '0')
    assert _twin_from_env() is None


def test_manager_health_reports_twin_availability(tmp_path):
    from models.manager.product.http_api import create_app
    from models.manager.product.twin_memory import LocalTwinMemory

    headers = {'Authorization': 'Bearer svc-tok', 'X-Manager-Subject': 'health-check'}
    app_on = create_app(
        str(tmp_path / 'on.db'),
        b'k' * 32,
        'svc-tok',
        twin=LocalTwinMemory.from_env(str(tmp_path / 'twin_on')),
    )
    h_on = TestClient(app_on).get('/manager/health', headers=headers)
    assert h_on.status_code == 200
    assert h_on.json()['twin_available'] is True
    assert h_on.json()['twin_backend'] == 'LocalTwinMemory'

    app_off = create_app(str(tmp_path / 'off.db'), b'k' * 32, 'svc-tok', twin=None)
    h_off = TestClient(app_off).get('/manager/health', headers=headers)
    assert h_off.status_code == 200
    assert h_off.json()['twin_available'] is False
    assert h_off.json()['twin_backend'] is None


def test_local_twin_episodic_diff_updates_belief_state_and_hydrates_llm_twin(tmp_path):
    from models.manager.product.twin_memory import LocalTwinMemory

    mem = LocalTwinMemory(str(tmp_path / 'episodic.sqlite'))
    mem.create('subj-1', ANS)
    assert mem.belief_state('subj-1') is None

    b1 = mem.record_intervention_diff(
        'subj-1',
        session_id='sess-01',
        stimulus='2:40am replaying meeting comment',
        intervention_kind='send',
        response_text='Put the phone down and wrote one line on paper.',
        clinging_before=0.80,
        predicted_clinging_after=0.50,
        observed_clinging_after=0.40,
        is_real_observation=True,
    )
    assert b1['n_observations'] == 1
    assert b1['n_real_observations'] == 1
    assert b1['last_session_id'] == 'sess-01'
    assert abs(b1['mean_abs_error'] - 0.10) < 1e-6
    assert 0.0 <= b1['clinging_level'] <= 1.0
    assert 0.0 < b1['uncertainty'] < 1.0

    # Second observation (synthetic) does not inflate n_real_observations
    b2 = mem.record_intervention_diff(
        'subj-1',
        session_id='sess-02',
        stimulus='deep work focus block',
        intervention_kind='pass',
        response_text='Stayed focused undisturbed.',
        clinging_before=0.35,
        predicted_clinging_after=0.30,
        observed_clinging_after=0.30,
        is_real_observation=False,
    )
    assert b2['n_observations'] == 2
    assert b2['n_real_observations'] == 1
    assert b2['uncertainty'] < b1['uncertainty']

    # Subject isolation
    assert mem.belief_state('subj-2') is None
    assert mem.episodic_diffs('subj-2') == []

    # Hydrate dynamic LLMDigitalTwin and verify real rollout
    def fake_llm(prompt, ctx):
        assert 'sess-01' in prompt
        assert 'wake up on time' in prompt
        return {'response_text': 'Stepping away for a breath.', 'clinging_after': 0.25, 'intrusiveness': 0.1}

    twin = mem.hydrate_llm_twin('subj-1', model_id='osim-8b', responder=fake_llm)
    assert len(twin.memories) == 2
    assert twin.memories[0].session_id == 'sess-01'
    assert twin.memories[0].is_real_observation is True
    assert len(twin.prediction_errors) == 2
    roll = twin.rollout('3am rumination', 'send', 'Close the tab for tonight.')
    assert roll.is_llm_backed is True
    assert roll.predicted_clinging_after == 0.25

    # Deletion wipes belief state and episodic diffs cleanly
    mem.delete('subj-1')
    assert mem.belief_state('subj-1') is None
    assert mem.episodic_diffs('subj-1') == []

