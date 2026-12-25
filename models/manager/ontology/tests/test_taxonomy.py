"""TDD tests for T-B1: Typed Behavioral Ontology."""
import unittest

from models.manager.product.decision_records import _validate_v2_record
from models.manager.rl.letting_go import cases
from models.manager.ontology.taxonomy import (
    INTERVENTION_TYPES,
    OUTCOME_CHANNELS,
    SUFFERING_STATES,
    SURFACES,
    validate_decision_taxonomy,
)


class BehavioralOntologyTest(unittest.TestCase):
    def test_validates_known_ontology_and_rejects_unknown_or_conflated(self):
        self.assertIn('rumination', SUFFERING_STATES)
        self.assertIn('no_send', INTERVENTION_TYPES)
        self.assertIn('participant_benefit', OUTCOME_CHANNELS)
        self.assertIn('chat', SURFACES)

        ok = validate_decision_taxonomy(
            suffering_state='rumination',
            surface='chat',
            intervention='breath_reset',
            outcome_channel='participant_benefit',
        )
        self.assertTrue(ok['valid'])

        bad_state = validate_decision_taxonomy(
            suffering_state='unknown_mood',
            surface='chat',
            intervention='breath_reset',
            outcome_channel='participant_benefit',
        )
        self.assertFalse(bad_state['valid'])
        self.assertIn('unknown_suffering_state', bad_state['errors'])

        bad_outcome = validate_decision_taxonomy(
            suffering_state='overwhelm',
            surface='push',
            intervention='no_send',
            outcome_channel='engagement_plus_benefit',
        )
        self.assertFalse(bad_outcome['valid'])
        self.assertIn('unknown_outcome_channel', bad_outcome['errors'])

    def test_a_post_and_a_notification_are_the_same_kind_of_record(self):
        for surface in ('push', 'twitch', 'tiktok', 'x', 'instagram', 'threads', 'youtube', 'bluesky', 'blog'):
            with self.subTest(surface=surface):
                self.assertTrue(validate_decision_taxonomy(
                    suffering_state='clinging', surface=surface, intervention='teaching',
                    outcome_channel='participant_benefit')['valid'])
                _validate_v2_record({
                    'case_id': 'a1', 'surface': surface, 'decision_point_at': 1.0, 'available': True,
                    'consent': {'simulation': False, 'research_data': False, 'consent_version': 'none'},
                    'personal_history': {'persona_version': None, 'history_hash': 'none', 'prior_turns_count': 0},
                    'treatment_assigned': True, 'delivery_id': 'd1', 'policy_mode': 'stochastic',
                    'assigned_probability': .5, 'candidate_ids': ['with_name', 'without_name'],
                    'candidate_probabilities': {'with_name': .5, 'without_name': .5},
                    'chosen_action_id': 'with_name', 'intervention_type': 'teaching',
                    'policy_version': 'v1', 'backend': 'fixed', 'fallback': False, 'is_synthetic': True})

    def test_every_practice_room_theme_is_a_known_state(self):
        self.assertLessEqual({case.theme for case in cases()}, SUFFERING_STATES)


if __name__ == '__main__':
    unittest.main()
