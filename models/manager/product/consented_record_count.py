"""R-10 readout: consented, real v2 decision records per surface, toward 50 -> 100.

Reuses the ManagerBench v2 exporter (``export_cases.export_journal_cases``),
which already applies consent gating, availability, synthetic separation and
consent withdrawal, so the R-10 count and the benchmark intake can never
disagree. On top of it this adds only what R-10 asks for:

* per-surface counts over the four v2 surfaces (home, push, chat, poyo_tap);
* ``linked_to_outcome``: cases scorable after the window closes, including
  silence. Split by assigned arm as ``scorable``.
* ``behavior_observed`` counts decisions with an observed action so far,
  including negative events, even in open windows. Delivery alone and survey
  responses do not qualify. Sends require prior or same-time exposure.
  Distinct people are counted within each arm. Neither measure is relief.
  Only ``scorable_with_behavior`` shares the closed-window denominator of ``scorable``.
* unique pseudonymous person IDs and explicitly conflicting delivery events;
* unmatched events and distinct person/case pairs without any decision.
  These diagnostics never count toward consented volume or outcomes.
* scored benefit follow-up by assigned arm, separate from engagement. Missing
  means the observation window closed without a score, including when no
  survey was offered. A zero score is observed. Pending windows are separate.
* ``passes`` = real consented cases >= 100 (volume only, never proof of benefit).

Notification totals are never used as a stand-in (board #1863 R-10 row).
Read-only: it never writes to the journal.

The CLI requires a readable v2 source. In the product service environment::

    python3 -m models.manager.product.consented_record_count --ios

For a dedicated journal::

    python3 -m models.manager.product.consented_record_count --journal ~/.anicca/manager_decisions.jsonl
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import asdict, dataclass, field

from models.manager.product.decision_records import _V2_SURFACES
from models.manager.product.export_cases import WINDOW_SEC, export_journal_cases

R10_FIRST_TARGET = 50
R10_PASS_TARGET = 100
_UNOBSERVED = {'window_open', 'delivery_unconfirmed'}


@dataclass
class ArmFollowup:
    decisions: int = 0
    delivery_unconfirmed: int = 0
    benefit_observed: int = 0
    benefit_pending: int = 0
    benefit_missing: int = 0
    delivery_confirmed: int = 0
    post_exposure_benefit_observed: int = 0
    scorable: int = 0
    scorable_with_behavior: int = 0
    behavior_observed: int = 0
    people_with_behavior: int = 0


@dataclass
class R10Count:
    real_consented: int = 0
    by_surface: dict[str, int] = field(default_factory=dict)
    linked_to_outcome: int = 0
    excluded: dict[str, int] = field(default_factory=dict)
    first_target: int = R10_FIRST_TARGET
    pass_target: int = R10_PASS_TARGET
    unique_people: int = 0
    mismatched_delivery_events: int = 0
    conflicting_decisions: int = 0
    unmatched_cases: int = 0
    unmatched_events: int = 0
    followup_by_arm: dict[str, ArmFollowup] = field(default_factory=lambda: {
        'send': ArmFollowup(), 'no_send': ArmFollowup(),
    })

    @property
    def passes(self) -> bool:
        return self.real_consented >= self.pass_target

    def as_dict(self) -> dict:
        d = asdict(self)
        d['passes'] = self.passes
        return d


def count_journal(path: str | os.PathLike, now: float | None = None,
                  *, require_decisions: bool = False) -> R10Count:
    now = time.time() if now is None else now
    exported = export_journal_cases(path, now=now, include_synthetic=False,
                                    require_decisions=require_decisions)
    real = [c for c in exported['cases'] if c['is_synthetic'] is False]
    counts = exported['counts']
    result = R10Count(
        real_consented=len(real),
        by_surface={s: 0 for s in sorted(_V2_SURFACES)},
        unique_people=len({c['person_id'] for c in real}),
        mismatched_delivery_events=counts['mismatched_delivery_events'],
        conflicting_decisions=counts['conflicting_decisions'],
        unmatched_events=counts['unmatched_events'],
        unmatched_cases=counts['unmatched_cases'],
        excluded={k: v for k, v in counts.items() if k.startswith('excluded_')},
    )
    people = {name: set() for name in result.followup_by_arm}
    for c in real:
        result.by_surface[c['surface']] += 1
        name = 'send' if c['treatment_assigned'] else 'no_send'
        arm = result.followup_by_arm[name]
        if c['outcome_status'] not in _UNOBSERVED:
            arm.scorable += 1
            if c['behavior_observed']:
                arm.scorable_with_behavior += 1
        if c['behavior_observed']:
            arm.behavior_observed += 1
            people[name].add(c['person_id'])
        arm.decisions += 1
        if c['outcome_status'] == 'delivery_unconfirmed':
            arm.delivery_unconfirmed += 1
        if c['delivery_confirmed']:
            arm.delivery_confirmed += 1
        if c['post_exposure_benefit'] is not None:
            arm.post_exposure_benefit_observed += 1
        if c['participant_benefit'] is not None:
            arm.benefit_observed += 1
        elif now < c['decision_point_at'] + WINDOW_SEC:
            arm.benefit_pending += 1
        else:
            arm.benefit_missing += 1
    for name, arm in result.followup_by_arm.items():
        result.linked_to_outcome += arm.scorable
        arm.people_with_behavior = len(people[name])
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description='R-10 consented real v2 record count')
    sources = ap.add_mutually_exclusive_group()
    sources.add_argument('--journal', help='Read only this explicit v2 journal')
    sources.add_argument('--ios', action='store_true', help='Use the product service MANAGER_STORE_PATH')
    args = ap.parse_args(argv)
    store = os.environ.get('MANAGER_STORE_PATH')
    journal = os.environ.get('MANAGER_DECISION_JOURNAL')
    if args.journal is not None:
        source, path = 'explicit_journal', args.journal
    elif store and (args.ios or not journal):
        source, path = 'ios_store', store + '.decision-records.jsonl'
    elif journal and not store and not args.ios:
        source, path = 'decision_journal', journal
    else:
        print('R-10 source unavailable or ambiguous. Set MANAGER_STORE_PATH for --ios or supply --journal.', file=sys.stderr)
        return 2
    try:
        counts = count_journal(path, require_decisions=True).as_dict()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError):
        # No exception text: malformed rows and paths may contain participant identifiers.
        print('R-10 unavailable. Check journal access, v2 decisions and schema.', file=sys.stderr)
        return 2
    print(json.dumps(dict(source=source, **counts), ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == '__main__':  # pragma: no cover
    raise SystemExit(main())
