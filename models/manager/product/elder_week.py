"""Select a week of recorded ElderPath sermons from practice counts and codes."""
import json
from datetime import date


LANGUAGES = ('ja', 'en', 'es', 'fr', 'de', 'pt-BR')
WORRIES = ('work', 'words', 'future', 'blame', 'sleep', 'none')
LIMITS = {'minutes': 1440, 'deed': 1, 'kept': 5}
TOPICS = {
    'glass': 'appreciating what can break or change',
    'arrows': 'noticing distress added to pain',
    'kurabe': 'returning from comparison with others',
    'lute': 'balancing effort and rest',
    'kotoba': 'pausing before talking back',
    'guest': 'letting anger pass without feeding it',
    'kuyami': 'choosing the next words after regret',
    'rock': 'steadiness through praise and criticism',
    'isogi': 'feeling each step when rushing',
    'raft': 'letting go of an idea that served its purpose',
    'chou': 'sitting without chasing results',
    'leaves': 'focusing on the few things needed to ease distress',
    'yoru': 'resting away from the screen at bedtime',
    'mother': 'starting kindness with one person',
}


def week_prompt(body: dict) -> str:
    if not isinstance(body, dict) or set(body) != {'language', 'worry', 'hard', 'utc_offset', 'week'}:
        raise ValueError('request fields')
    if body['language'] not in LANGUAGES or body['worry'] not in WORRIES or body['hard'] is not False:
        raise ValueError('code or hard day')
    offset = body['utc_offset']
    if type(offset) is not int or not -840 <= offset <= 840:
        raise ValueError('utc_offset')
    week = body['week']
    if not isinstance(week, list) or len(week) != 7 or all(day is None for day in week):
        raise ValueError('week')
    for day in week:
        if day is None:
            continue
        if not isinstance(day, dict) or day.keys() != LIMITS.keys() or all(v is None for v in day.values()):
            raise ValueError('day')
        for key, value in day.items():
            if value is not None and (type(value) is not int or not 0 <= value <= LIMITS[key]):
                raise ValueError(key)

    records = dict(language=body['language'], worry=body['worry'], week=week)
    return (
        'Choose one recorded teaching per day for the next seven days. '
        'The past week runs oldest first through yesterday. A null day or field is unknown. '
        'Never fill gaps or treat null as zero. Minutes count sitting and walking, deed is 1 for '
        'any kind act and 0 for none, kept counts precepts kept out of five. '
        'Start with a topic matching the worry if given. Use recent changes in recorded minutes '
        'to balance effort with rest, and deed and kept patterns to choose opportunities for '
        'kindness or reflection without assuming which precept was involved. '
        'Return only {"sermons":[...]} with seven distinct IDs in order, no prose.\n'
        f'Topics: {json.dumps(TOPICS)}\nRecords: {json.dumps(records)}'
    )


def _unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError('duplicate key')
    return fields


def week_reply(text: str, *, start: str, language: str, stored: bool = False) -> dict:
    if not isinstance(start, str) or date.fromisoformat(start).isoformat() != start:
        raise ValueError('start')
    if language not in LANGUAGES or not isinstance(text, str):
        raise ValueError('language or text')
    try:
        reply = json.loads(text, object_pairs_hook=_unique_fields)
    except RecursionError as exc:
        raise ValueError('reply nesting') from exc
    metadata = {}
    if stored and isinstance(reply, dict) and 'plan_id' in reply:
        metadata['plan_id'] = reply.pop('plan_id')
    if not isinstance(reply, dict) or set(reply) != {'sermons'}:
        raise ValueError('reply fields')
    ids = reply['sermons']
    if (not isinstance(ids, list) or len(ids) != 7
            or any(not isinstance(name, str) or name not in TOPICS for name in ids)
            or len(set(ids)) != 7):
        raise ValueError('sermons')
    return dict(start=start, language=language, sermons=ids, **metadata)
