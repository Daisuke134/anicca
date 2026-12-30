"""R-12 data-rights gate for OSim-8B post-training (pre-GPU step).

Every source that may enter a post-training run is listed here with the
license its own publisher states, where that statement was read, and when.
A run is assembled per *lane*:

* ``research``: open research run (RULE OPEN-RESEARCH-FIRST). Sources with an
  unknown or non-commercial license may be used, but the resulting weights are
  marked research-only and may not be released commercially.
* ``commercial``: weights that may ship in products or be released under MIT
  (R-20). Every source, including the base checkpoint, needs a verified
  license from the commercial allowlist.

A source whose license has not been read from its publisher counts as
``unknown``; this module never guesses a license. Consented Anicca logs count
only when ``is_synthetic`` is False and consent was recorded; synthetic rows
are never training data for R-12 (RULE REAL-E2E-EVIDENCE).

Best practice followed: record license per artifact with the SPDX identifier
the publisher declares, and keep research/NC lanes separate from commercial
reuse (Hugging Face dataset/model card ``license`` field; SPDX license list).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Sequence

# SPDX ids we accept for commercial reuse of weights trained on the source.
COMMERCIAL_OK = frozenset({'MIT', 'Apache-2.0', 'BSD-3-Clause', 'CC-BY-4.0', 'CC0-1.0'})
NON_COMMERCIAL = frozenset({'CC-BY-NC-4.0', 'CC-BY-NC-SA-4.0', 'CC-BY-NC-ND-4.0'})
UNKNOWN = 'unknown'
LANES = ('research', 'commercial')


@dataclass(frozen=True)
class TrainingSource:
    source_id: str
    kind: str  # 'base_model' | 'dataset' | 'first_party_logs'
    hub_id: str
    license: str  # SPDX id as the publisher states it, or 'unknown'
    license_evidence: str  # where the license was read ('' when unknown)
    read_at: str  # ISO date of the read ('' when unknown)
    note: str = ''
    rows_available: int | None = None  # None = not counted yet

    def license_status(self) -> str:
        if self.license == UNKNOWN or not self.license_evidence:
            return 'unknown'
        if self.license in COMMERCIAL_OK:
            return 'commercial_ok'
        if self.license in NON_COMMERCIAL:
            return 'non_commercial'
        return 'needs_review'


# Licenses below were read from each publisher's own page on 2026-12-12.
SOURCES: tuple[TrainingSource, ...] = (
    TrainingSource(
        source_id='osim-8b-mid',
        kind='base_model',
        hub_id='cmu-lti/osim-8b-mid',
        license='MIT',
        license_evidence='https://huggingface.co/cmu-lti/osim-8b-mid (model card license: MIT; base Qwen/Qwen3-8B-Base)',
        read_at='2026-12-12',
        note=(
            'Weights are MIT. Its card says it was midtrained on the OdysSim corpus of 62 public '
            'behavioral datasets but does not list their licenses, so the OdysSim corpus itself '
            'is tracked separately as unknown.'
        ),
    ),
    TrainingSource(
        source_id='psych-101',
        kind='dataset',
        hub_id='marcelbinz/Psych-101',
        license='Apache-2.0',
        license_evidence='https://huggingface.co/datasets/marcelbinz/Psych-101 (dataset card license: Apache-2.0)',
        read_at='2026-12-12',
        note='160 experiments, 60,092 participants, 10.7M choices; citation requested (Centaur, arXiv 2410.20268).',
        rows_available=60092,
    ),
    TrainingSource(
        source_id='socsci210',
        kind='dataset',
        hub_id='socratesft/SocSci210',
        license=UNKNOWN,
        license_evidence='',
        read_at='',
        note='Repository page shows no license field (read 2026-12-12); paper arXiv 2509.05830. Research lane only until the publisher states one.',
    ),
    TrainingSource(
        source_id='odyssim-corpus',
        kind='dataset',
        hub_id='OdysSim collection (62 public behavioral datasets)',
        license=UNKNOWN,
        license_evidence='',
        read_at='',
        note='Per-dataset licenses not listed on the osim-8b-mid card; needs a per-dataset audit before commercial use.',
    ),
    TrainingSource(
        source_id='mame-re',
        kind='dataset',
        hub_id='MaMe-Re (comedy)',
        license=UNKNOWN,
        license_evidence='',
        read_at='',
        note='No publisher license read yet.',
    ),
    TrainingSource(
        source_id='anicca-consented-v2',
        kind='first_party_logs',
        hub_id='server.py v2 decision records (is_synthetic=False, consent recorded)',
        license='first-party-consented',
        license_evidence='anicca#9786 (consented v2 records from iOS V13)',
        read_at='2026-12-12',
        note='R-10 research consent alone does not authorize training. Count unverified.',
        rows_available=None,
    ),
)


@dataclass
class LaneReport:
    lane: str
    usable: list[str] = field(default_factory=list)
    excluded: dict[str, str] = field(default_factory=dict)
    weights_release: str = ''
    blockers: list[str] = field(default_factory=list)

    @property
    def ready(self) -> bool:
        return not self.blockers


def _first_party_usable(src: TrainingSource) -> tuple[bool, str]:
    if src.rows_available is None:
        return False, 'training consent count unmeasured (R-10)'
    if type(src.rows_available) is not int or src.rows_available <= 0:
        return False, 'no consented real records yet (R-10)'
    return True, ''


def assemble_lane(lane: str, sources: Sequence[TrainingSource] = SOURCES) -> LaneReport:
    """Decide which sources may enter a run in ``lane`` and what the weights may become."""
    if lane not in LANES:
        raise ValueError(f'unknown lane {lane!r}; expected one of {LANES}')
    report = LaneReport(lane=lane)
    base = [s for s in sources if s.kind == 'base_model']
    if len(base) != 1:
        raise ValueError('exactly one base_model source is required')

    for src in sources:
        status = src.license_status()
        if src.kind == 'first_party_logs':
            ok, why = _first_party_usable(src)
            if ok:
                report.usable.append(src.source_id)
            else:
                report.excluded[src.source_id] = why
            continue
        if lane == 'commercial' and status != 'commercial_ok':
            report.excluded[src.source_id] = f'license {status} ({src.license})'
            if src.kind == 'base_model':
                report.blockers.append(f'base model {src.source_id} license is {status}')
            continue
        if lane == 'research' and status == 'needs_review':
            report.excluded[src.source_id] = f'license {src.license} needs manual review'
            continue
        report.usable.append(src.source_id)

    datasets = [s for s in sources if s.source_id in report.usable and s.kind != 'base_model']
    if not datasets:
        report.blockers.append('no training data usable in this lane')

    if lane == 'commercial':
        report.weights_release = 'MIT-compatible (all inputs commercial_ok)'
    else:
        used = {s.source_id: s.license_status() for s in sources if s.source_id in report.usable}
        if any(v != 'commercial_ok' for k, v in used.items() if k != 'anicca-consented-v2'):
            report.weights_release = 'research-only (includes unknown/non-commercial sources)'
        else:
            report.weights_release = 'MIT-compatible (all inputs commercial_ok)'
    return report


def manifest_rows(sources: Iterable[TrainingSource] = SOURCES) -> list[dict[str, str]]:
    return [
        {
            'source_id': s.source_id,
            'kind': s.kind,
            'hub_id': s.hub_id,
            'license': s.license,
            'status': s.license_status() if s.kind != 'first_party_logs' else 'first_party',
            'evidence': s.license_evidence,
            'read_at': s.read_at,
        }
        for s in sources
    ]
