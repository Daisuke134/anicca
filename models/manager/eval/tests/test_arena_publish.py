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
    cfg = dict(max_tokens=128, enable_thinking_requested=None, enable_thinking_applied=False,
               json_grammar_requested=False, json_grammar_applied=False, inference_mode="chat")
    rows = [dict(r.to_dict(), ablation=cfg) for r in (receipt("a"), receipt("b"), partial)]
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
