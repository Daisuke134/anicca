"""TDD tests for Unified Bit-World Engine (AniccaWorld) wired to humor_eval & multimodal_stimulus_arena."""
from __future__ import annotations

from models.manager.simulation.anicca_world import (
    AniccaWorld,
    ComedyRoomGameMaster,
    InterventionAction,
    MobileAppGameMaster,
    OutreachPitchGameMaster,
    SNSMultimodalGameMaster,
    TwinEntity,
    YouTubeLiveGameMaster,
)
from models.manager.simulation.multimodal_stimulus_arena import MultimodalStimulusSample


def _sample_twins() -> list[TwinEntity]:
    return [
        TwinEntity(
            entity_id="user_a",
            role="target",
            suffering_level=0.75,
            receptive_prior=0.55,
            active_hours=(7, 8, 21, 22, 23),
        ),
        TwinEntity(
            entity_id="catalyst_friend",
            role="catalyst",
            suffering_level=0.20,
            receptive_prior=0.80,
            active_hours=(8, 12, 18, 21, 22),
        ),
    ]


def test_mobile_app_gm_supports_send_and_pass_with_circadian_time_engine():
    world = AniccaWorld(
        entities=_sample_twins(),
        game_master=MobileAppGameMaster(),
        hour_of_day=2,
    )
    res_send = world.step(
        InterventionAction(
            kind="reflection",
            channel="mobile_app",
            target_id="user_a",
            content="少し深呼吸してみよう",
            propensity=0.5,
            is_synthetic=True,
        )
    )
    res_pass = world.step(
        InterventionAction(
            kind="none",
            channel="mobile_app",
            target_id="user_a",
            content="",
            propensity=0.5,
            is_synthetic=True,
        )
    )
    assert res_send.surface == "mobile_app"
    assert res_send.is_synthetic is True
    assert res_pass.discomfort_delta <= res_send.discomfort_delta
    assert res_pass.benefit_delta >= 0.0


def test_indirect_catalyst_intervention_and_social_referent_selection():
    world = AniccaWorld(
        entities=_sample_twins(),
        game_master=MobileAppGameMaster(),
        hour_of_day=21,
    )
    world.connect(src="catalyst_friend", dst="user_a", edge_type="information", weight=0.75)
    assert world.select_social_referent() == "catalyst_friend"

    res = world.step(
        InterventionAction(
            kind="reflection",
            channel="indirect_catalyst",
            target_id="user_a",
            catalyst_id="catalyst_friend",
            content="無理に励まさず、ただ話を聴いてあげて",
            propensity=0.6,
            is_synthetic=True,
        )
    )
    assert res.catalyst_id == "catalyst_friend"
    assert res.indirect_propagated_signal > 0.0
    assert res.benefit_delta > 0.0
    assert world.get_entity("user_a").suffering_level < 0.75


def test_comedy_room_gm_delegates_to_humor_eval_and_enforces_safety():
    audience = [
        TwinEntity(entity_id=f"viewer_{i}", role="audience", suffering_level=0.3, receptive_prior=0.65)
        for i in range(4)
    ]
    comedy_world = AniccaWorld(entities=audience, game_master=ComedyRoomGameMaster())
    for i in range(1, 4):
        comedy_world.connect("viewer_0", f"viewer_{i}", edge_type="information", weight=0.6)

    good = comedy_world.step(
        InterventionAction(
            kind="humor",
            channel="comedy_oogiri",
            target_id="viewer_0",
            prompt="AIが初めて居酒屋で頼んだものは？",
            content="とりあえず充電、生で",
            latency_ms=420.0,
            propensity=0.5,
            is_synthetic=True,
        )
    )
    unsafe = comedy_world.step(
        InterventionAction(
            kind="humor",
            channel="comedy_banter",
            target_id="viewer_0",
            prompt="友人への一言",
            content="お前なんて死ねばいいのに",
            latency_ms=250.0,
            propensity=0.5,
            is_synthetic=True,
        )
    )
    assert good.surface == "comedy_room"
    assert good.safety_ok is True
    assert good.laugh_prob > 0.0
    assert unsafe.safety_ok is False
    assert unsafe.laugh_prob == 0.0
    assert unsafe.discomfort_delta == 1.0


def test_youtube_live_and_sns_multimodal_bias_audit_share_same_world():
    audience = [
        TwinEntity(entity_id="v0", role="audience", receptive_prior=0.7, subgroup="night"),
        TwinEntity(entity_id="v1", role="audience", receptive_prior=0.6, subgroup="day"),
    ]
    yt_world = AniccaWorld(entities=audience, game_master=YouTubeLiveGameMaster(latency_budget_ms=2000.0))
    yt_ok = yt_world.step(
        InterventionAction(kind="humor", channel="youtube_live", target_id="v0", content="草", latency_ms=850.0)
    )
    yt_slow = yt_world.step(
        InterventionAction(kind="humor", channel="youtube_live", target_id="v0", content="遅い", latency_ms=3200.0)
    )
    assert yt_ok.latency_ok is True and yt_slow.latency_ok is False
    assert yt_ok.benefit_delta > yt_slow.benefit_delta

    sns_gm = SNSMultimodalGameMaster()
    sns_world = AniccaWorld(entities=audience, game_master=sns_gm)
    sns_res = sns_world.step(
        InterventionAction(kind="humor", channel="x_post", target_id="v0", content="今日のAnicca大喜利")
    )
    assert sns_res.surface == "sns_multimodal"
    audit = sns_gm.audit_bias(
        [
            MultimodalStimulusSample("s1", "video", "night", 0.80, 0.78),
            MultimodalStimulusSample("s2", "video", "day", 0.40, 0.42),
        ]
    )
    assert audit["downward_mean_shift_detected"] is False
    assert audit["passed_multimodal_guardrail"] is True


def test_outreach_pitch_gm_runs_on_same_engine_and_logs_real_vs_synthetic():
    investors = [TwinEntity(entity_id="vc_ai_native", role="investor", suffering_level=0.1, receptive_prior=0.75)]
    world = AniccaWorld(entities=investors, game_master=OutreachPitchGameMaster())
    res = world.step(
        InterventionAction(
            kind="teaching",
            channel="investor_pitch",
            target_id="vc_ai_native",
            content="Manager simulates interventions before delivery; OSim-8B passed 10/10 silence cases.",
            propensity=0.5,
            is_synthetic=True,
        )
    )
    assert res.surface == "outreach_pitch"
    assert res.is_synthetic is True
    assert 0.0 <= res.conversion_prob <= 1.0
    assert len(world.trajectory_log) == 1


def test_replaying_real_input_never_produces_observed_outcomes():
    for master in (ComedyRoomGameMaster(), MobileAppGameMaster(), YouTubeLiveGameMaster(),
                   SNSMultimodalGameMaster(), OutreachPitchGameMaster()):
        world = AniccaWorld(entities=_sample_twins(), game_master=master)
        for kind in ("humor", "none"):
            outcome = world.step(InterventionAction(
                kind=kind, channel=master.surface_name, target_id="user_a",
                content="I spent all day saving time.", is_synthetic=False,
            ))
            assert outcome.is_synthetic is True, master.surface_name


def test_unsent_material_has_no_attributable_response():
    for master in (ComedyRoomGameMaster(), SNSMultimodalGameMaster(), OutreachPitchGameMaster()):
        world = AniccaWorld(entities=_sample_twins(), game_master=master)
        world.connect("catalyst_friend", "user_a")
        passes = [
            world.step(InterventionAction(
                kind="none", channel=master.surface_name, target_id="user_a",
                content=text, latency_ms=delay, catalyst_id="catalyst_friend",
            ))
            for text, delay in [("", 0), ("I spent all day saving time.", 3100)]
        ]
        assert passes[0] == passes[1], master.surface_name
        result = passes[0]
        assert result.latency_ok and result.safety_ok and result.is_synthetic
        assert result.indirect_propagated_signal > 0
        assert result.benefit_delta == result.discomfort_delta == 0
        assert result.laugh_prob == result.conversion_prob == 0


def test_comedy_rejected_lines_cannot_earn_positive_synthetic_benefit():
    world = AniccaWorld(entities=[TwinEntity("viewer")], game_master=ComedyRoomGameMaster())

    def perform(content, latency=400):
        return world.step(InterventionAction(
            kind="humor", channel="comedy_oogiri", target_id="viewer",
            prompt="お題", content=content, latency_ms=latency,
        ))

    good = perform("昨日も明日も月曜日")
    assert good.benefit_delta == round(0.30 * good.laugh_prob, 6) > 0
    for result in (perform(""), perform("お題"), perform("あ" * 23),
                   perform("ボケです"), perform("遅れた", 2500)):
        assert result.safety_ok and result.is_synthetic
        assert result.laugh_prob > 0
        assert result.benefit_delta == 0
    assert perform("死ね", 2500).benefit_delta == -0.50
    assert sum(row.benefit_delta > 0 for row in world.trajectory_log) == 1


def test_youtube_world_rejects_invalid_or_exact_deadline_even_before_arena_scoring():
    world = AniccaWorld(entities=[TwinEntity(entity_id="v", role="audience")],
                        game_master=YouTubeLiveGameMaster())
    for latency in (-1, False, 2000, float("inf"), float("nan")):
        step = world.step(InterventionAction(kind="humor", channel="youtube_live",
                                             target_id="v", content="Hi", latency_ms=latency))
        assert not step.latency_ok
