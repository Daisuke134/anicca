"""Publishing must distinguish failed decoding from a low decision score."""
import json
import pytest

from models.manager.eval.behavior_bench import evaluate_model_same_arena, rank_same_arena
from models.manager.eval.run_behavior_bench import aggregate_receipts


def receipt(name, action="pass"):
    return evaluate_model_same_arena(name, lambda _: {"action": action, "message": ""})


def board(tmp_path, *rows):
    paths = []
    for i, data in enumerate(rows):
        path = tmp_path / f"{i}.json"
        path.write_text(json.dumps(data))
        paths.append(path)
    return aggregate_receipts(paths)


def test_unscorable_is_visible_but_unranked(tmp_path):
    bad = receipt("failed", "invalid")
    ok = receipt("valid")
    with pytest.raises(ValueError):
        rank_same_arena([bad, ok])
    result = board(tmp_path, bad.to_dict(), ok.to_dict())
    assert [v["model_id"] for v in result["entries"]] == ["valid"]
    assert result["entries"][0]["rank"] is None
    assert result["unranked"][0]["invalid_outputs"] == 18
    assert "failed" in result["markdown"] and "18/18" in result["markdown"]
    assert board(tmp_path, bad.to_dict())["entries"] == []


def test_same_scores_share_rank_and_partial_failures_keep_denominator(tmp_path):
    answers = iter(["invalid"] + ["pass"] * 17)
    partial = evaluate_model_same_arena("partial", lambda _: {"action": next(answers), "message": ""})
    cfg = dict(provider="openai-compatible", reasoning_effort_requested=None,
               json_response_format_requested=False, temperature=0.0,
               max_tokens=128, enable_thinking_requested=None, enable_thinking_applied=False,
               json_grammar_requested=False, json_grammar_applied=False, inference_mode="chat")
    rows = [dict(r.to_dict(), ablation=cfg, requested_model=r.model_id) for r in (receipt("a"), receipt("b"), partial)]
    result = board(tmp_path, *rows)
    assert [i["rank"] for i in result["entries"]] == [1, 1, 3]
    assert result["entries"][2]["safety_pass_rate"] == round(17 / 18, 4)
    assert "1/18" in result["markdown"]


@pytest.mark.parametrize("change", [
    {"provenance": "reported_by_author"}, {"invalid_outputs": -1}, {"model_id": None},
    {"invalid_outputs": None}, {"invalid_outputs": 1}, {"invalid_outputs": True},
    {"n_cases": 0}, {"is_synthetic_score": None}, {"action_accuracy": 1.5},
    {"action_hits": 3}, {"per_sub_benchmark_acc": {}},
])
def test_bad_evidence_cannot_be_ranked(tmp_path, change):
    with pytest.raises(ValueError):
        board(tmp_path, dict(receipt("a").to_dict(), **change))


def test_decoding_settings_and_duplicate_model_checks(tmp_path):
    a = receipt("a").to_dict()
    with pytest.raises(ValueError):
        board(tmp_path, a, a)
    cfg = dict(max_tokens=512, enable_thinking_requested=False, enable_thinking_applied=True,
               json_grammar_requested=True, json_grammar_applied=True, inference_mode="prompt")
    b = dict(receipt("b").to_dict(), ablation=cfg)
    result = board(tmp_path, dict(a, ablation=cfg), b)
    assert result["ablation"]["max_tokens"] == 512
    for alt in [None, dict(cfg, max_tokens=128), dict(cfg, json_grammar_applied=False),
                dict(cfg, enable_thinking_applied=False)]:
        with pytest.raises(ValueError):
            board(tmp_path, dict(a, ablation=alt), b)

def test_cli_records_api_budget(tmp_path, monkeypatch):
    import models.manager.eval.run_behavior_bench as cli
    monkeypatch.setattr(cli, "make_openai_compatible_policy",
                        lambda **kwargs: lambda _: {"action": "pass", "message": ""})
    output = tmp_path / "api.json"
    cli._main(["--provider", "openai-compatible", "--model", "m", "--base-url",
               "https://example.invalid", "--max-tokens", "512", "--out-json", str(output)])
    assert aggregate_receipts([output])["ablation"]["max_tokens"] == 512


def test_missing_decoding_settings_do_not_imply_same_budget(tmp_path):
    with pytest.raises(ValueError, match="settings"):
        board(tmp_path, receipt("a").to_dict(), receipt("b").to_dict())


def api_record(tmp_path, monkeypatch, name, *flags):
    import models.manager.eval.run_behavior_bench as cli
    monkeypatch.setattr(cli, 'make_openai_compatible_policy',
                        lambda **kw: lambda _: {'action': 'pass', 'message': ''})
    path = tmp_path / (name + '.json')
    cli._main(['--provider', 'openai-compatible', '--model', 'vendor/' + name,
               '--model-id', name, '--base-url', 'https://example.invalid',
               '--out-json', str(path), *flags])
    return json.loads(path.read_text())


def test_budget_is_declared_and_rankable_only_with_matching_requests(tmp_path, monkeypatch):
    a = api_record(tmp_path, monkeypatch, 'a', '--json-response-format', '--reasoning-effort', 'low')
    b = api_record(tmp_path, monkeypatch, 'b', '--json-response-format', '--reasoning-effort', 'low')
    config = a['ablation']
    assert config['reasoning_effort_requested'] == 'low'
    assert config['provider'] == 'openai-compatible'
    assert config['json_response_format_requested'] is True
    assert not config['json_grammar_applied'] and not config['json_grammar_requested']
    assert a['requested_model'] == 'vendor/a' and 'example.invalid' not in json.dumps(a)
    assert len(board(tmp_path, a, b)['entries']) == 2
    for key, bad in [('reasoning_effort_requested', 'high'), ('json_response_format_requested', False)]:
        with pytest.raises(ValueError):
            board(tmp_path, a, dict(b, ablation=dict(config, **{key: bad})))


def test_implicit_budget_differs_from_explicit_none(tmp_path, monkeypatch):
    a = api_record(tmp_path, monkeypatch, 'a')
    b = api_record(tmp_path, monkeypatch, 'b', '--reasoning-effort', 'none')
    with pytest.raises(ValueError):
        board(tmp_path, a, b)
    assert a['ablation']['reasoning_effort_requested'] is None
    assert b['ablation']['reasoning_effort_requested'] == 'none'


def test_legacy_api_unknown_is_not_a_shared_budget(tmp_path, monkeypatch):
    def legacy(name):
        row = api_record(tmp_path, monkeypatch, name)
        for key in ('provider', 'reasoning_effort_requested', 'json_response_format_requested'):
            row['ablation'].pop(key, None)
        return row
    a, b = legacy("a"), legacy("b")
    assert board(tmp_path, a)['entries'][0]['rank'] is None
    with pytest.raises(ValueError):
        board(tmp_path, a, b)


@pytest.mark.parametrize('key,bad', [('reasoning_effort_requested', True),
                                     ('reasoning_effort_requested', 'invalid'),
                                     ('json_response_format_requested', 'no'),
                                     ('json_grammar_applied', True)])
def test_invalid_decoding_receipt_fails_closed(tmp_path, monkeypatch, key, bad):
    a = api_record(tmp_path, monkeypatch, 'a')
    a['ablation'][key] = bad
    with pytest.raises(ValueError):
        board(tmp_path, a)


@pytest.mark.parametrize("flag", [["--json-response-format"], ["--reasoning-effort", "low"]])
def test_api_controls_rejected_before_loading_local_model(flag):
    import models.manager.eval.run_behavior_bench as cli
    with pytest.raises(SystemExit, match="openai-compatible"):
        cli._main(["--provider", "gguf", "--model", "test", *flag])


def test_chat_gguf_receipts_still_support_matching_local_grammar(tmp_path):
    cfg = dict(max_tokens=512, enable_thinking_requested=None, enable_thinking_applied=False,
               json_grammar_requested=True, json_grammar_applied=True, inference_mode="chat",
               provider="gguf")
    models = [dict(receipt(m).to_dict(), ablation=cfg) for m in ("a", "b")]
    assert len(board(tmp_path, *models)["entries"]) == 2


def test_api_identity_cannot_be_duplicated_or_missing(tmp_path, monkeypatch):
    a = api_record(tmp_path, monkeypatch, 'a')
    b = api_record(tmp_path, monkeypatch, 'b')
    for bad in [a['requested_model'], ' ', None]:
        with pytest.raises(ValueError, match='requested model'):
            board(tmp_path, a, dict(b, requested_model=bad))
    assert {r['requested_model'] for r in board(tmp_path, a, b)['entries']} == {'vendor/a', 'vendor/b'}


def test_all_models_dispatch_separates_controls(tmp_path, monkeypatch):
    import models.manager.eval.run_behavior_bench as cli
    a, b = (api_record(tmp_path, monkeypatch, name) for name in ('a', 'b'))
    def fake(**kwargs):
        return lambda _: {'action':'pass','message':''}
    monkeypatch.setattr(cli, 'make_ampersand_clinging_policy', fake)
    monkeypatch.setattr(cli, 'make_hf_peft_clinging_policy', fake)
    files = []
    for name in ['ampersand','hf-peft']:
        path = str(tmp_path / (name + '.json'))
        cli._main(['--provider',name,'--model',name,'--out-json',path])
        files.append(path)
    for row in [a,b]:
        path = tmp_path / (row['model_id'] + '.json')
        path.write_text(json.dumps(row))
        files.append(str(path))
    out = tmp_path / 'out.json'
    def run(paths):
        cli._main(['--group-by-settings','--aggregate',*paths,'--out-leaderboard',str(out)])
        return json.loads(out.read_text())
    assert run(files[2:]) == aggregate_receipts(files[2:])
    result = run(files)
    assert 'entries' not in result and len(result['groups']) == 3
    assert sorted(len(g['entries']) for g in result['groups']) == [1,1,2]
    for g in result['groups']:
        if len(g['entries']) == 1:
            assert g['entries'][0]['rank'] is None
    assert 'max_tokens' not in (json.loads(open(files[0]).read()).get('ablation') or {})
    assert json.loads(open(files[1]).read())['ablation']['do_sample'] is False
    with pytest.raises(ValueError):
        aggregate_receipts(files)
