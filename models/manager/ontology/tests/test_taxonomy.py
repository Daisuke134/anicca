"""TDD tests for T-B1: Typed Behavioral Ontology."""
import unittest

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


if __name__ == '__main__':
    unittest.main()
