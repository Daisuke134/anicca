import base64
import pytest

from models.manager.simulation.anicca_world import TwinEntity
from models.manager.simulation.realtime_intervention import (
    Turn, simulate, session_config, speech_request, EchoStream,
)


def make(**opts):
    return Turn(**dict(dict(decision="send", ms=500, invited=True, consent=True,
                            safe=True, wants_comedy=True), **opts))


@pytest.mark.parametrize("deny", [dict(decision="pass"), dict(decision="unknown"),
                                   dict(invited=False), dict(consent=False), dict(ms=2000),
                                   dict(ms=-1), dict(ms=float('nan')), dict(safe=False)])
def test_no_automatic_speech(deny):
    result = simulate(TwinEntity("p"), make(**deny))
    assert result.action == "none"
    assert speech_request(result, "line") is None


def test_matched_counterfactuals_and_no_carryover():
    user = TwinEntity("p", memory=["private"])
    result = simulate(user, make())
    assert result.action == "humor"
    assert {a.kind for a in result.branches} == {"none", "reflection", "humor"}
    assert all(a.is_synthetic for a in result.branches)
    assert user.memory == ["private"] and user.suffering_level == 0.5
    assert simulate(user, make(wants_comedy=False)).action == "reflection"
    assert simulate(user, make(), hour=2).action == "none"
    payload = speech_request(result, "時計も二度寝。")
    assert payload["response"]["conversation"] == "none"
    assert "private" not in str(payload)
    assert not session_config()["session"]["audio"]["input"]["turn_detection"]["create_response"]
    with pytest.raises(ValueError):
        session_config("unknown")


def stream():
    return EchoStream("room", "resp", simulate(TwinEntity("p"), make()), video_consent=True)


def chunk(data=b"ab", response="resp"):
    return dict(type="response.output_audio.delta", response_id=response,
                delta=base64.b64encode(data).decode())


def test_pcm_and_exactly_one_final_chunk():
    relay = stream()
    assert not relay.feed(chunk(response="stale"))
    assert not relay.feed(chunk())
    first = relay.feed(chunk(b"cd"))
    assert first["properties"] == dict(modality="audio", audio="YWI=", done=False,
                                       sample_rate=24000, inference_id="resp")
    done = dict(type="response.done", response=dict(id="resp", status="completed"))
    last = relay.feed(done)
    assert last["properties"]["done"] and last["properties"]["audio"] == "Y2Q="
    assert not relay.feed(done) and not relay.feed(chunk())


def test_no_external_audio_if_stopped_malformed_or_no_video_consent():
    with pytest.raises(ValueError):
        EchoStream("room", "resp", simulate(TwinEntity("p"), make()), video_consent=False)
    with pytest.raises(ValueError):
        EchoStream("room", "resp", simulate(TwinEntity("p"), make(decision="pass")), video_consent=True)
    for stop in [chunk(b"x"), dict(type="input_audio_buffer.speech_started"),
                 dict(type="response.done", response=dict(id="resp", status="cancelled")),
                 dict(type="error")]:
        relay = stream()
        assert not relay.feed(chunk())
        assert relay.feed(stop)["event_type"] == "conversation.interrupt"
        assert not relay.feed(chunk())
        assert not relay.feed(chunk())


@pytest.mark.parametrize("ms", [True, False, None, "10", 10**500])
def test_bad_clock_is_not_permission(ms):
    assert simulate(TwinEntity("p"), make(ms=ms)).action == "none"


def test_timeout_cannot_be_promoted_to_a_voice_plan():
    from dataclasses import replace
    result = simulate(TwinEntity("p"), make(ms=2200))
    assert not result.branches[1].latency_ok
    assert not speech_request(replace(result, action="reflection"), "ignored")


def test_cancel_both_paths_once():
    relay = stream()
    assert relay.interrupt()["event_type"] == "conversation.interrupt"
    assert relay.take_cancel() == {"type": "response.cancel", "response_id": "resp"}
    assert relay.take_cancel() is None
    relay = stream()
    relay.feed(chunk())
    relay.feed(dict(type="response.done", response=dict(id="resp", status="completed")))
    assert relay.interrupt()["event_type"] == "conversation.interrupt"
    assert relay.take_cancel() is None
