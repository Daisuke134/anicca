"""Local fixtures exercise the producer wire formats, never real participants."""
import json
import subprocess
import sys
from pathlib import Path


from models.manager.product.decision_records import ingest
from models.manager.simulation.youtube_live_runner import YouTubeLiveProductionRunner

FIXTURE = Path(__file__).parents[2] / 'product/tests/fixtures/ios_v13_decision_records.json'


def report(*args):
    done = subprocess.run([sys.executable, '-m', 'models.manager.eval.r19_source_audit', *args],
                          capture_output=True, text=True)
    assert done.returncode == 3, done.stderr
    assert 'private-fixture' not in done.stdout + done.stderr
    result = json.loads(done.stdout)
    assert result['verdict'] == 'HOLD'
    assert all(s['participant_benefit'] is None for s in result['sources'].values())
    return result['sources']


def test_current_ios_contract_and_withdrawal(tmp_path):
    body = json.loads(FIXTURE.read_text())
    journal = tmp_path / 'local.jsonl'
    for record in [body['chat_decision'], *body['events'], body['push_decision']]:
        ingest(journal, 'private-fixture', record)
    raw = journal.read_bytes()
    ios = report('--ios-journal', journal)['ios']
    assert ios['status'] == 'unsupported'
    assert ios['reason'] == 'consent_covers_timing_and_reactions_only'
    assert ios['research_v1_decisions'] == ios['deterministic'] == 2
    assert journal.read_bytes() == raw
    ingest(journal, 'private-fixture', body['consent_revoked'])
    assert report('--ios-journal', journal)['ios']['research_v1_decisions'] == 0


def test_consent_scope_cannot_expand_or_be_inferred(tmp_path):
    journal = tmp_path / 'journal'
    for i, change in enumerate([
        {'consent': {'consent_version': 'private-fixture', 'simulation': True, 'research_data': True}},
        {'is_synthetic': True},
        {'consent': {'consent_version': 'research-v1-2026-12-11', 'simulation': True, 'research_data': False}},
    ]):
        body = json.loads(FIXTURE.read_text())['chat_decision']
        body['record'].update(change)
        ingest(journal, f'owner{i}', body)
    ios = report('--ios-journal', journal)['ios']
    assert ios['research_v1_decisions'] == 0
    assert ios['unknown_version_excluded'] == 1
    assert ios['reason'] == 'unknown_consent_version'


def test_live_native_telemetry_has_no_eligible_benefit(tmp_path):
    path = tmp_path / 'live.jsonl'
    runner = YouTubeLiveProductionRunner(dry_run=True)
    runner.evaluate_and_act(window_id='private-fixture', now_sec=10, candidate_text='test', latency_ms=100)
    runner.record_followup_outcome(window_id='private-fixture', followup_window_sec=20,
                                   observed_laugh_delta=1, observed_velocity_delta=1, observed_retention_delta=1)
    runner.export_zero_pii_jsonl(path)
    live = report('--live-jsonl', path)['youtube_live']
    assert live['synthetic_pairs'] == 1 and live['unverified_pairs'] == 0
    assert live['reason'] == 'audience_proxies_only'
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    rows[1]['is_synthetic'] = False
    path.write_text(''.join(json.dumps(row)+'\n' for row in rows))
    assert report('--live-jsonl', path)['youtube_live']['status'] == 'invalid'


def test_comedy_preferences_are_unverified_and_separate(tmp_path):
    path = tmp_path / 'audit.json'
    data = dict(schema='offline_blind_ballot_audit_v1', integrity='PASS',
                human_declared_ballots=5, synthetic_ballots=2, total_ballots=7)
    path.write_text(json.dumps(data))
    comedy = report('--comedy-audit', path)['comedy']
    assert comedy['reason'] == 'preferences_only'
    assert comedy['synthetic_ballots'] == 2 and comedy['unverified_ballots'] == 5
    path.write_text(json.dumps(dict(data, total_ballots=4)))
    assert report('--comedy-audit', path)['comedy']['status'] == 'invalid'


def test_missing_unavailable_and_invalid_are_not_zero(tmp_path):
    path = tmp_path / 'private-fixture.json'
    sources = report('--ios-journal', path)
    assert sources['ios']['status'] == 'unavailable'
    assert 'research_v1_decisions' not in sources['ios']
    assert sources['comedy']['status'] == 'not_supplied'
    path.write_text('{private-fixture')
    sources = report('--comedy-audit', path, '--ios-journal', path, '--live-jsonl', path)
    assert all(s['status'] == 'invalid' for s in sources.values())


def test_wrong_input_cannot_look_like_an_empty_ios_journal(tmp_path):
    path = tmp_path / 'misc.jsonl'
    path.write_text(json.dumps({'record_type': 'outcome', 'window_id': 'private-fixture'}))
    assert report('--ios-journal', path)['ios']['status'] == 'invalid'
    path.write_text('')
    ios = report('--ios-journal', path)['ios']
    assert ios['research_v1_decisions'] == 0
    assert ios['reason'] == 'no_consented_v2_decisions'
