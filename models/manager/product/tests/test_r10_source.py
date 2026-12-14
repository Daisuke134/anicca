"""Validate the local operator CLI using a real ingest and synthetic fixtures."""
import json
from pathlib import Path

import pytest

from models.manager.product.consented_record_count import main
from models.manager.product.decision_records import ingest
from models.manager.product.tests.test_micro_intervention_loop import _v2_decision, _v2_event, T0


@pytest.fixture
def journals(monkeypatch, tmp_path):
    store = tmp_path / 'private-owner.db'
    ios = Path(str(store) + '.decision-records.jsonl')
    api = tmp_path / 'private-owner.jsonl'
    monkeypatch.setenv('MANAGER_STORE_PATH', str(store))
    monkeypatch.setenv('MANAGER_DECISION_JOURNAL', str(api))
    ingest(api, 'private-owner', _v2_decision('1'*64, 'api', is_synthetic=False, surface='home'))
    return ios, api


def test_ios_cannot_silently_count_other_api(journals, capsys, monkeypatch):
    ios, api = journals
    ingest(ios, 'private-owner', _v2_decision('2'*64, 'app', is_synthetic=False, surface='chat'))
    assert main([]) == 2
    assert not capsys.readouterr().out
    for flags, source, surface in [(['--ios'], 'ios_store', 'chat'),
                                   (['--journal', str(api)], 'explicit_journal', 'home')]:
        assert main(flags) == 0
        output = capsys.readouterr().out
        assert 'private-owner' not in output
        counts = json.loads(output)
        assert counts['source'] == source
        assert counts['by_surface'][surface] == counts['unique_people'] == 1
    monkeypatch.delenv('MANAGER_STORE_PATH')
    assert main([]) == 0
    assert json.loads(capsys.readouterr().out)['source'] == 'decision_journal'
    assert main(['--ios']) == 2
    assert not capsys.readouterr().out
    monkeypatch.delenv('MANAGER_DECISION_JOURNAL')
    assert main([]) == 2
    assert not capsys.readouterr().out


@pytest.mark.parametrize('body', [None, '', '{"schema_version":"v1"}', 'private-owner',
                                  '{"schema_version":"v2","person_id":"private-owner"}'])
def test_missing_empty_legacy_corrupt_never_report_zero(journals, capsys, body):
    ios, _ = journals
    if body is not None:
        ios.write_text(body)
    assert main(['--journal', str(ios)]) == 2
    result = capsys.readouterr()
    assert result.out == '' and result.err and 'private-owner' not in result.err
    assert ios.exists() == (body is not None)


def test_observed_zero_after_exclusions(journals, capsys, monkeypatch):
    ios, _ = journals
    monkeypatch.delenv('MANAGER_DECISION_JOURNAL')
    ingest(ios, 'p', _v2_decision('2'*64, 'app', is_synthetic=False))
    ingest(ios, 'p', _v2_event('3'*64, 'other', 'consent_revoked', T0+5))
    assert main([]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out['source'] == 'ios_store'
    assert out['real_consented'] == 0 and not out['passes']
    assert out['excluded']['excluded_no_consent'] == 1


def test_valid_row_cannot_hide_partial_or_invalid_decision(journals, capsys):
    ios, _ = journals
    ingest(ios, 'p', _v2_decision('2'*64, 'app', is_synthetic=False))
    row = json.loads(ios.read_text())
    row.update(case_id='second', treatment_assigned='false')
    with ios.open('a') as f:
        f.write(json.dumps(row)+'\n')
    assert main(['--ios']) == 2
    assert not capsys.readouterr().out
