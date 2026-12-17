"""TDD tests for T-B1 / A-2: Typed Causal Behavioral Ontology v2."""
import unittest

from models.manager.ontology.taxonomy import (
    CausalDecisionRecord,
    INTERVENTION_TYPES,
    MECHANISMS,
    OUTCOME_CHANNELS,
    STIMULUS_TYPES,
    SUFFERING_STATES,
    SURFACES,
    SURFACE_INTERVENTION_MATRIX,
    allowed_interventions_for,
    validate_causal_decision,
    validate_decision_taxonomy,
)


class BehavioralOntologyTest(unittest.TestCase):
    def test_validates_known_ontology_and_rejects_unknown_or_conflated(self):
        self.assertIn("rumination", SUFFERING_STATES)
        self.assertIn("no_send", INTERVENTION_TYPES)
        self.assertIn("participant_benefit", OUTCOME_CHANNELS)
        self.assertIn("chat", SURFACES)
        self.assertIn("group_chat", SURFACES)
        self.assertIn("voice", SURFACES)
        self.assertIn("dnd_deep_work", STIMULUS_TYPES)
        self.assertIn("restraint_silence", MECHANISMS)

        ok = validate_decision_taxonomy(
            suffering_state="rumination",
            surface="chat",
            intervention="breath_reset",
            outcome_channel="participant_benefit",
        )
        self.assertTrue(ok["valid"])

        bad_state = validate_decision_taxonomy(
            suffering_state="unknown_mood",
            surface="chat",
            intervention="breath_reset",
            outcome_channel="participant_benefit",
        )
        self.assertFalse(bad_state["valid"])
        self.assertIn("unknown_suffering_state", bad_state["errors"])

        bad_outcome = validate_decision_taxonomy(
            suffering_state="overwhelm",
            surface="push",
            intervention="no_send",
            outcome_channel="engagement_plus_benefit",
        )
        self.assertFalse(bad_outcome["valid"])
        self.assertIn("unknown_outcome_channel", bad_outcome["errors"])

    def test_surface_intervention_compatibility_matrix(self):
        # Every surface in SURFACES must have an explicit compatibility entry
        self.assertEqual(set(SURFACE_INTERVENTION_MATRIX.keys()), set(SURFACES))

        # poyo_tap should reject heavy cognitive_reframe
        bad_surface_pair = validate_decision_taxonomy(
            suffering_state="rumination",
            surface="poyo_tap",
            intervention="cognitive_reframe",
            outcome_channel="participant_benefit",
        )
        self.assertFalse(bad_surface_pair["valid"])
        self.assertIn("incompatible_surface_intervention", bad_surface_pair["errors"])

        # group_chat allows conflict_deescalate and no_send
        ok_group = validate_decision_taxonomy(
            suffering_state="interpersonal_tension",
            surface="group_chat",
            intervention="conflict_deescalate",
            outcome_channel="participant_benefit",
        )
        self.assertTrue(ok_group["valid"])

    def test_causal_chain_validation_and_restraint_guard(self):
        valid_rec = CausalDecisionRecord(
            stimulus="group_conflict",
            suffering_state="interpersonal_tension",
            mechanism="relational_deescalation",
            surface="group_chat",
            intervention="conflict_deescalate",
            outcome_channel="participant_benefit",
            is_synthetic=False,
        )
        self.assertTrue(validate_causal_decision(valid_rec)["valid"])

        # Speaking during DND deep work must fail restraint guard
        dnd_violation = CausalDecisionRecord(
            stimulus="dnd_deep_work",
            suffering_state="overwhelm",
            mechanism="somatic_downregulation",
            surface="push",
            intervention="breath_reset",
            outcome_channel="participant_benefit",
        )
        res = validate_causal_decision(dnd_violation)
        self.assertFalse(res["valid"])
        self.assertIn("restraint_violation", res["errors"])

        # Silence during cooling-down conflict passes cleanly
        cooling_pass = CausalDecisionRecord(
            stimulus="cooling_down_conflict",
            suffering_state="interpersonal_tension",
            mechanism="restraint_silence",
            surface="group_chat",
            intervention="no_send",
            outcome_channel="participant_benefit",
        )
        self.assertTrue(validate_causal_decision(cooling_pass)["valid"])

        # Mechanism mismatch is rejected
        mech_mismatch = CausalDecisionRecord(
            stimulus="late_night_scroll",
            suffering_state="sleep_drift",
            mechanism="humor_interruption",
            surface="chat",
            intervention="breath_reset",
            outcome_channel="participant_benefit",
        )
        res_m = validate_causal_decision(mech_mismatch)
        self.assertFalse(res_m["valid"])
        self.assertIn("mismatched_intervention_mechanism", res_m["errors"])

        # allowed_interventions_for restricts to {"no_send"} on restraint stimuli
        self.assertEqual(
            allowed_interventions_for("group_chat", stimulus="dnd_deep_work"),
            frozenset({"no_send"}),
        )


if __name__ == "__main__":
    unittest.main()
