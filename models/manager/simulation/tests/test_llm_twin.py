import pytest

from models.manager.simulation.llm_twin import LLMDigitalTwin


def test_llm_twin_fails_closed_without_responder():
    twin = LLMDigitalTwin(twin_id="u-001", model_id="osim-8b", responder=None)
    with pytest.raises(RuntimeError, match="static/decisive fallback is forbidden"):
        twin.rollout("3am rumination", "send", "Take one slow breath.", require_llm=True)


def test_llm_twin_rollout_and_dynamic_memory_evolution():
    seen_prompts = []

    def fake_llm_responder(prompt, meta):
        seen_prompts.append(prompt)
        # Simulates a model responding differently once episodic memory accumulates
        if meta["memory_count"] == 0:
            return {"response_text": "Okay, I'll put my phone down.", "clinging_after": 0.35, "intrusiveness": 0.1}
        return {"response_text": "That helped again, feeling lighter.", "clinging_after": 0.2, "intrusiveness": 0.05}

    twin = LLMDigitalTwin(
        twin_id="u-002",
        model_id="osim-8b",
        responder=fake_llm_responder,
        profile_summary="Late-night ruminator, sensitive to nagging",
        clinging_level=0.8,
        intrusiveness_sensitivity=0.6,
    )

    r1 = twin.rollout("Replaying meeting at 2:45am", "send", "Screen down, exhale 4 seconds.")
    assert r1.is_llm_backed is True
    assert r1.predicted_clinging_after == 0.35

    entry = twin.update_from_observation(
        session_id="s-01",
        stimulus="Replaying meeting at 2:45am",
        intervention_kind="send",
        response_text="Put phone down and slept",
        observed_clinging_after=0.30,
        predicted_clinging_after=r1.predicted_clinging_after,
        observed_intrusiveness=0.2,
        is_real_observation=True,
    )
    assert entry.clinging_delta == -0.5
    assert twin.clinging_level == 0.30
    assert twin.mean_prediction_mae == 0.05
    assert twin.intrusiveness_sensitivity < 0.6  # adapted downward from 0.6 toward 0.2

    r2 = twin.rollout("Comparing on X at night", "send", "Name one small step today.")
    assert "s-01" in r2.prompt_used  # episodic memory carried into next LLM prompt
    assert r2.predicted_clinging_after == 0.2
