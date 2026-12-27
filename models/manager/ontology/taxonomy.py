"""T-B1: Typed Behavioral Ontology for Anicca Suffering States, Surfaces, Interventions & Outcomes."""

SUFFERING_STATES = frozenset({
    'rumination',
    'social_comparison',
    'isolation',
    'overwhelm',
    'sleep_drift',
    'clinging',
    'worry',
    'anger',
    'regret',
    'lonely',
})

SURFACES = frozenset({
    'home',
    'push',
    'chat',
    'poyo_tap',
    'game',
    'twitch',
    'comedy_room',
    'x',
    'tiktok',
    'instagram',
    'threads',
    'youtube',
    'bluesky',
    'blog',
})

INTERVENTION_TYPES = frozenset({
    'breath_reset',
    'cognitive_reframe',
    'future_self',
    'social_reachout',
    'comedy_spark',
    'mindful_pause',
    'teaching',
    'meditation',
    'precept_review',
    'good_deed',
    'no_send',
})

OUTCOME_CHANNELS = frozenset({
    'proximal_engagement',
    'participant_benefit',
})


def validate_decision_taxonomy(
    *,
    suffering_state: str,
    surface: str,
    intervention: str,
    outcome_channel: str,
) -> dict:
    errors = []
    if suffering_state not in SUFFERING_STATES:
        errors.append('unknown_suffering_state')
    if surface not in SURFACES:
        errors.append('unknown_surface')
    if intervention not in INTERVENTION_TYPES:
        errors.append('unknown_intervention_type')
    if outcome_channel not in OUTCOME_CHANNELS:
        errors.append('unknown_outcome_channel')
    return {'valid': len(errors) == 0, 'errors': errors}
