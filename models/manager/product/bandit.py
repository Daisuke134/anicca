"""Explore/exploit layer on top of the twin simulation (anicca-ops #1543).

Mechanisms copied in kind, not assets: Duolingo (bandit round per notification,
logged selection probability, small-sample shrink, recency penalty), Netflix
(log propensity + context snapshot, replay), DoorDash (Beta posterior + Thompson
sampling). Experimental, unvalidated: nothing here has seen real outcomes yet.

Per person and nudge kind: Beta(a0 + k*m + successes, b0 + k*(1-m) + failures),
where m = the twin's simulated score / 10 (a prior, not a label), successes and
failures come from that person's own last WINDOW_DAYS of labeled outcomes.
Choice: with probability EXPLORE pick uniformly among eligible candidates (fixed
explore slot); otherwise Thompson-sample each eligible candidate's Beta and take
the best after a recency penalty. The logged propensity is
EXPLORE/n + (1-EXPLORE)*P(Thompson picks i), P estimated by Monte Carlo.
"""
import random

A0, B0 = 2.0, 6.0          # population prior Beta(2,6), mean 0.25 (placeholder, 未確認: refit from data)
PRIOR_STRENGTH = 4.0       # how many pseudo-observations the twin score is worth
EXPLORE = 0.10
RECENCY_FACTOR = 0.7       # multiply a kind's sampled value if shown in the last 24h
WINDOW_DAYS = 30
MC = 400
CLIP = 10.0


MIN_MARKET_N = 50          # labeled decisions needed before a language/market prior replaces the global one
MARKET_STRENGTH = 8.0


def market_prior(successes, failures):
    """Beta prior for one language/market from its own pooled outcomes; global default if too few."""
    n = successes + failures
    if n < MIN_MARKET_N:
        return {'a0': A0, 'b0': B0, 'source': 'global_default', 'n': n}
    p = min(max(successes / n, 0.02), 0.98)
    return {'a0': MARKET_STRENGTH * p, 'b0': MARKET_STRENGTH * (1 - p), 'source': 'market_fit', 'n': n}


def posterior(kind_stats, kind, m, prior=None):
    s, f = kind_stats.get(kind, (0, 0))
    a0, b0 = (prior['a0'], prior['b0']) if prior else (A0, B0)
    return a0 + PRIOR_STRENGTH * m + s, b0 + PRIOR_STRENGTH * (1.0 - m) + f


def choose(eligible, twin_scores, kind_stats, recent_kinds, rng=None, explore=EXPLORE, mc=MC, prior=None):
    """eligible: list of candidate dicts (id, kind). Returns (choice_id, propensity, details)."""
    rng = rng or random.Random()
    n = len(eligible)
    if n == 0:
        raise ValueError('no eligible candidates')
    params = {c['id']: posterior(kind_stats, c['kind'], twin_scores[c['id']] / 10.0, prior) for c in eligible}
    penalty = {c['id']: (RECENCY_FACTOR if c['kind'] in recent_kinds else 1.0) for c in eligible}

    def draw():
        return max(eligible, key=lambda c: rng.betavariate(*params[c['id']]) * penalty[c['id']])['id']
    wins = {c['id']: 0 for c in eligible}
    for _ in range(mc):
        wins[draw()] += 1
    p_ts = {i: w / mc for i, w in wins.items()}
    explored = rng.random() < explore
    choice = rng.choice(eligible)['id'] if explored else draw()
    propensity = explore / n + (1.0 - explore) * p_ts[choice]
    return choice, max(propensity, 1e-3), {
        'prior': (prior or {'source': 'global_default'}).get('source'), 'explored': explored, 'explore_rate': explore, 'posterior': {i: [round(a, 3), round(b, 3)] for i, (a, b) in params.items()},
        'recency_penalized': sorted(i for i, p in penalty.items() if p < 1.0), 'p_thompson': p_ts}
