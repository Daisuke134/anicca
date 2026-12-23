"""Common paired session diagnostic. Positive changes mean less self-reported burden.

No clinical cutoff, causal estimator, unique-person count or training signal.
Inputs must be consented, deduplicated observations, never simulation branches.
"""
import json
from dataclasses import asdict
from statistics import mean


def change(before, after):
    for value in (before, after):
        if value is not None and (type(value) is not int or not 0 <= value <= 4):
            raise ValueError('expected a 0..4 rating')
    if before is None:
        raise ValueError('missing baseline')
    return None if after is None else before - after


def summarize(rows):
    result = {}
    for arm in ('play', 'wait'):
        group = [row for row in rows if row['arm'] == arm]
        paired = [row for row in group if row['pull_after'] is not None and row['distress_after'] is not None]
        stats = result[arm] = dict(assigned=len(group), answered=len(paired), missing=len(group)-len(paired))
        changes = [(change(r['pull'], r['pull_after']), change(r['distress'], r['distress_after']))
                   for r in paired]
        stats['joint'] = dict(
            both_better=sum(p > 0 and d > 0 for p, d in changes),
            any_worse=sum(p < 0 or d < 0 for p, d in changes),
            pull_better_distress_worse=sum(p > 0 and d < 0 for p, d in changes),
            distress_better_pull_worse=sum(d > 0 and p < 0 for p, d in changes),
        ) if changes else None
        for index, field in enumerate(('pull', 'distress')):
            diffs = [pair[index] for pair in changes]
            stats[field] = dict(better=sum(v > 0 for v in diffs), worse=sum(v < 0 for v in diffs),
                                unchanged=diffs.count(0), mean_change=mean(diffs) if diffs else None)
    result['difference'] = {}
    for field in ('pull', 'distress'):
        a, b = (result[arm][field]['mean_change'] for arm in ('play', 'wait'))
        result['difference'][field] = a-b if None not in (a, b) else None
    return result


def river_policy():
    """Compile two fixed branches. Mobile assumptions are a proxy, not calibrated game effects."""
    from models.manager.simulation.anicca_world import (
        AniccaWorld, InterventionAction, MobileAppGameMaster, TwinEntity)
    from models.manager.ontology.taxonomy import validate_decision_taxonomy

    class River(MobileAppGameMaster):
        surface_name = 'game'

    decisions, branches = {}, []
    for arm, kind in [('play', 'action'), ('wait', 'none')]:
        world = AniccaWorld(entities=[TwinEntity('synthetic')], game_master=River())
        branch = world.step(InterventionAction(kind, 'game', 'synthetic'))
        if not (branch.is_synthetic and branch.safety_ok and branch.latency_ok):
            raise ValueError('invalid simulated branch')
        branches.append(asdict(branch))
        action = 'mindful_pause' if arm == 'play' else 'no_send'
        if not validate_decision_taxonomy(suffering_state='rumination', surface='game',
                                         intervention=action, outcome_channel='participant_benefit')['valid']:
            raise ValueError('unknown taxonomy')
        decisions[arm] = dict(
            schema_version='v2', surface='game', available=True,
            consent=dict(simulation=False, research_data=True, consent_version='river-v1'),
            personal_history=dict(persona_version=None, history_hash='no-history', prior_turns_count=0),
            treatment_assigned=arm == 'play', assigned_probability=.5, policy_mode='stochastic',
            candidate_ids=['mindful_pause'], candidate_probabilities={'mindful_pause': 1.0},
            chosen_action_id=action, intervention_type=action, policy_version='river-v1',
            backend='AniccaWorld/randomized', fallback=False, is_synthetic=False)
    return dict(decisions=decisions, branches=branches, probability_play=.5,
                changes=[[change(a, b) for b in range(5)] for a in range(5)])


if __name__ == '__main__':
    print(json.dumps(river_policy(), sort_keys=True, indent=2))
