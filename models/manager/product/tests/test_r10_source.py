"""Validate the local operator CLI using a real ingest and synthetic fixtures."""
import fcntl
import hashlib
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


def _refused(capsys):
    assert main(['--ios']) == 2
    stream = capsys.readouterr()
    assert not stream.out and 'R-10 unavailable' in stream.err
    assert 'private-owner' not in stream.err


@pytest.mark.parametrize('suffix', ['.repair-pending', '.erased-' + hashlib.sha256(
    b'decision-erasure\0private-owner').hexdigest()])
def test_erasure_pauses_counts_and_training_export(journals, capsys, suffix):
    from models.manager.product.export_cases import export_journal_cases

    ios, _ = journals
    ingest(ios, 'private-owner', _v2_decision('2'*64, 'app', is_synthetic=False))
    signal = Path(str(ios) + suffix)
    signal.touch()
    _refused(capsys)
    with pytest.raises(OSError):
        export_journal_cases(ios)
    assert signal.exists() and not Path(str(ios) + '.lock').exists()
    ios.unlink()
    ingest(ios, 'peer', _v2_decision('3'*64, 'other', is_synthetic=False))
    if suffix == '.repair-pending':
        signal.unlink()
    assert main(['--ios']) == 0
    assert json.loads(capsys.readouterr().out)['unique_people'] == 1


def test_read_during_writer_lock(journals, capsys):
    ios, _ = journals
    ingest(ios, 'p', _v2_decision('2'*64, 'app', is_synthetic=False))
    with open(str(ios) + '.lock', 'wb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        _refused(capsys)
    assert main(['--ios']) == 0


@pytest.mark.parametrize('suffix', ['', '.lock'])
@pytest.mark.parametrize('kind', ['symlink', 'hardlink'])
def test_refuse_alias_of_journal_or_lock(journals, capsys, suffix, kind):
    ios, _ = journals
    ingest(ios, 'p', _v2_decision('2'*64, 'app', is_synthetic=False))
    target = Path(str(ios) + suffix)
    if suffix:
        target.touch()
    original = target.rename(str(target) + '.other')
    if kind == 'symlink':
        target.symlink_to(original)
    else:
        target.hardlink_to(original)
    _refused(capsys)


@pytest.mark.parametrize('suffix', ['', '.lock', '.repair-pending'])
def test_snapshot_changed_during_read(journals, capsys, monkeypatch, suffix):
    ios, _ = journals
    ingest(ios, 'p', _v2_decision('2'*64, 'app', is_synthetic=False))
    parse = json.loads

    def replace_during_parse(line, **kwargs):
        if suffix:
            Path(str(ios) + suffix).touch()
        else:
            copy = ios.with_suffix('.replacement')
            copy.write_bytes(ios.read_bytes())
            copy.replace(ios)
        return parse(line, **kwargs)

    monkeypatch.setattr(json, 'loads', replace_during_parse)
    _refused(capsys)


@pytest.mark.parametrize('damage', ['duplicate_owner', 'duplicate_consent', 'padded', 'partial'])
def test_damaged_row_cannot_change_identity_or_consent(journals, capsys, damage):
    ios, _ = journals
    ingest(ios, 'private-owner', _v2_decision('2'*64, 'app', is_synthetic=False))
    line = ios.read_text()
    if damage == 'duplicate_owner':
        line = '{"person_id":"peer",' + line[1:]
    elif damage == 'duplicate_consent':
        line = line.replace('"research_data":', '"research_data":false,"research_data":')
    elif damage == 'padded':
        line = line.replace('private-owner', 'private-owner ')
    else:
        line = line.rstrip()
    ios.write_text(line)
    _refused(capsys)
