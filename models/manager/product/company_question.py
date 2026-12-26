"""One question a day: what should we be doing, using or measuring that we are not?

The company already keeps a table of best practice and a loop that refreshes it (anicca-ops
``team/BEST-PRACTICE-REGISTRY.md``). This module does not replace either. It chooses today's question,
accepts an answer only when it brought a source, a number and a change, and says when the loop stopped.
It reads files and prints; it never posts, buys or changes anything.
"""
import argparse
from datetime import date
import json
import re

# area: (the question, the number that answers it). The order is the order of the first round.
AREAS = {
    'practice': ('Did more people let go this week, and how do we know?', 'people who practised on 3 of the last 7 days'),
    'leading': ('Where does the app still wait for the person instead of leading them?', 'steps that need typing or a choice'),
    'listening': ('Who did we talk to, and what stopped them?', 'people we talked to this week'),
    'returning': ('What do the best habit apps do to bring people back that we do not?', 'share who practise on day 30'),
    'sermons': ('Which sermon did people hear to the end, and which did they leave?', 'share who heard it to the end'),
    'bells': ('Which bell was followed by practice, and which was ignored?', 'share of bells followed by practice'),
    'experiments': ('Which change did we make without a number before and after?', 'changes tested this week'),
    'channels': ('Which channel brought people who practised, and which one is empty?', 'people who practised, by channel'),
    'languages': ('In which language or country can nobody find or understand us yet?', 'languages where a native reader approved it'),
    'tools': ('Which open tool would do this better than what we built?', 'tools tried on real work this week'),
    'programmes': ('Which accelerator, grant or award is open that we have not entered?', 'open programmes not entered'),
    'safety': ('How could our words have hurt someone this week?', 'risky replies found, and fixed'),
    'money': ('Who paid this week, who stopped, and why?', 'people paying'),
    'still': ('Which number has not moved for seven days, and what will we stop or change?', 'numbers that did not move'),
}


def read_registry(text):
    """Area and last checked date for each numbered row; ``None`` when a row has no date."""
    rows = {}
    for line in text.splitlines():
        cells = [c.strip() for c in re.split(r'(?<!\\)\|', line.strip().strip('|'))]
        if len(cells) >= 3 and cells[0].isdigit():
            m = re.match(r'\d{4}-\d\d-\d\d', cells[-1])
            rows[cells[1]] = date.fromisoformat(m[0]) if m else None
    return rows


def pick(answered, today):
    """The area nobody has looked at, else the one that waited longest; ``None`` once all are done today."""
    area = min(AREAS, key=lambda a: answered.get(a) or date.min)
    last = answered.get(area)
    if last and last >= today:
        return None
    question, number = AREAS[area]
    return {'area': area, 'question': question, 'number': number, 'waited_days': (today - last).days if last else None}


def report(registry, lines, today):
    """``lines`` are past answers. A number nobody measured is written ``UNKNOWN: why``, never left out."""
    answered, incomplete = {}, 0
    for line in lines:
        day = date.fromisoformat(line['date'])
        if line['area'] not in AREAS or day > today:
            raise ValueError(f"unknown area or a date in the future: {line['area']} {day}")
        if all(str(line.get(k) or '').strip() for k in ('source', 'number', 'change')):
            answered[line['area']] = max(day, answered.get(line['area'], day))
        else:
            incomplete += 1
    checked = max((d for d in read_registry(registry).values() if d), default=None)
    latest = max([d for d in (checked, *answered.values()) if d], default=None)
    stopped = (today - latest).days if latest else None
    return {'today': pick(answered, today), 'answered': {a: str(d) for a, d in answered.items()}, 'incomplete': incomplete,
            'registry_last_checked': str(checked) if checked else None, 'stopped_days': stopped,
            'stopped': stopped is None or stopped > 1}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry', required=True, help='BEST-PRACTICE-REGISTRY.md')
    p.add_argument('--answers', help='JSON lines with date, area, source, number and change')
    p.add_argument('--today', type=date.fromisoformat, required=True)
    a = p.parse_args()
    with open(a.registry, encoding='utf-8') as f:
        registry = f.read()
    if not read_registry(registry):
        p.error('no numbered rows found: the registry is empty or its layout changed')
    lines = []
    if a.answers:
        with open(a.answers, encoding='utf-8') as f:
            lines = [json.loads(x) for x in f if x.strip()]
    print(json.dumps(report(registry, lines, a.today), ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
