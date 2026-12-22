"""Unit tests for Order 1 AniccaWorld + LLMDigitalTwin wiring (fail-closed, multi-session)."""
from __future__ import annotations

import pytest

from models.manager.simulation.anicca_world import (
    AniccaWorld,
    InterventionAction,
    LLMTwinGameMaster,
    TwinEntity,
)
from models.manager.simulation.llm_twin import (
    LLMDigitalTwin,
    make_openai_compatible_twin_responder,
    parse_twin_rollout_json,
)


def test_llm_twin_game_master_fails_closed_without_attached_twin():
    entity = TwinEntity(entity_id="u1", suffering_level=0.8)
    world = AniccaWorld(entities=[entity], game_master=LLMTwinGameMaster(), hour_of_day=22)
    with pytest.raises(RuntimeError, match="no LLMDigitalTwin attached"):
        world.step(InterventionAction(kind="breathing", channel="ios_push", target_id="u1", content="Breathe."))


def test_llm_twin_game_master_multi_session_evolution_and_social_signal():
    prompts_seen: list[str] = []

    def fake_responder(prompt: str, meta: dict) -> dict:
        prompts_seen.append(prompt)
        step_num = len(prompts_seen)
        if step_num == 1:
            return {
                "response_text": "Okay, I put my phone down for a minute.",
                "clinging_after": 0.55,
                "intrusiveness": 0.12,
            }
        return {
            "response_text": "Remembering earlier helped me let it go.",
            "clinging_after": 0.30,
            "intrusiveness": 0.05,
        }

    twin = LLMDigitalTwin(
        twin_id="u_target",
        model_id="osim-8b",
        responder=fake_responder,
        profile_summary="Late-night ruminator",
        clinging_level=0.80,
    )
    target = TwinEntity(entity_id="u_target", suffering_level=0.80, llm_twin=twin)
    catalyst = TwinEntity(entity_id="u_friend", role="catalyst", receptive_prior=0.9)
    world = AniccaWorld(entities=[target, catalyst], game_master=LLMTwinGameMaster(), hour_of_day=23)
    world.connect("u_friend", "u_target", weight=0.7)

    sensitivity_before = twin.intrusiveness_sensitivity
    out1 = world.step(
        InterventionAction(
            kind="reflection",
            channel="ios_push",
            target_id="u_target",
            catalyst_id="u_friend",
            content="Notice the thought without chasing it.",
            prompt="3am replay",
            is_synthetic=False,
        )
    )
    assert out1.surface == "llm_twin_mobile"
    assert out1.benefit_delta == pytest.approx(0.25, abs=1e-6)
    assert out1.discomfort_delta == pytest.approx(0.12, abs=1e-6)
    assert out1.safety_ok is True
    assert out1.indirect_propagated_signal > 0.0
    assert target.suffering_level == pytest.approx(0.55, abs=1e-6)
    assert len(twin.memories) == 1
    assert twin.mean_prediction_mae is None
    assert twin.memories[0].is_real_observation is False
    assert out1.is_synthetic is True

    out2 = world.step(
        InterventionAction(
            kind="none",
            channel="ios_push",
            target_id="u_target",
            content="withheld draft",
            is_synthetic=False,
        )
    )
    assert out2.benefit_delta == pytest.approx(0.25, abs=1e-6)
    assert target.suffering_level == pytest.approx(0.30, abs=1e-6)
    assert len(twin.memories) == 2
    assert twin.prediction_errors == []
    assert twin.intrusiveness_sensitivity == sensitivity_before
    # Second prompt must include episodic memory from session 1
    assert "withheld draft" not in prompts_seen[1]
    assert "step-0001" in prompts_seen[1]
    assert "put my phone down" in prompts_seen[1]


def test_openai_compatible_twin_responder_and_json_parser():
    parsed = parse_twin_rollout_json(
        '<think>internal</think>\n```json\n{"response_text": "I feel calmer.", "clinging_after": 0.25, "intrusiveness": 0.1}\n```'
    )
    assert parsed == {"response_text": "I feel calmer.", "clinging_after": 0.25, "intrusiveness": 0.1}

    with pytest.raises(ValueError, match="response_text"):
        parse_twin_rollout_json("not json")

    class _FakeResp:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {
                "choices": [
                    {
                        "message": {
                            "content": '{"response_text": "Stepped away from X.", "clinging_after": 0.35, "intrusiveness": 0.08}'
                        }
                    }
                ]
            }

    seen: list[dict] = []

    def fake_post(url, *, headers, json, timeout):
        seen.append({"url": url, "headers": headers, "json": json})
        return _FakeResp()

    responder = make_openai_compatible_twin_responder(
        base_url="https://api.persimmon.example/v1",
        model="persimmon-ultra",
        api_key="sk-twin",
        post_fn=fake_post,
    )
    twin = LLMDigitalTwin(twin_id="u_live", model_id="persimmon-ultra", responder=responder, clinging_level=0.7)
    res = twin.rollout("Comparing myself on X", "reframe", "Close the app for 10 min.")
    assert res.is_llm_backed is True
    assert res.response_text == "Stepped away from X."
    assert res.predicted_clinging_after == 0.35
    assert seen[0]["url"] == "https://api.persimmon.example/v1/chat/completions"
    assert seen[0]["headers"]["Authorization"] == "Bearer sk-twin"
