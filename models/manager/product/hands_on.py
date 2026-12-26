"""Work that does not scale, checked every day: who we talked to, and what is about to be posted.

Y Combinator's advice for a company this size is to win people one at a time and to talk to them.
Nobody does that by accident, so a day is not finished until each kind of work below was done once.
Input holds no names and no words people wrote, only counts. This module reads and reports; it never
posts, writes to anyone or changes a queue.
"""
import argparse
from collections import defaultdict
import html
import json
import re
import sys

DAILY = {'asked': 'talk with one person who agreed to, and ask the five questions',
         'made_for_one': 'make one teaching for one person who asked',
         'fixed': 'fix the one thing that person tripped on',
         'told': 'tell that story, without the person in it unless they said yes'}
TEACHES = re.compile(r'法句経|経典|仏|ブッダ|執着|手放|無常|気づ|瞑想|五戒|善行|長老|渇き'
                     r'|\b(?:dhamma\w*|dharma|dhp|buddh\w*|let(?:ting)? go|craving|clinging|impermanen\w*|mindful\w*'
                     r'|meditat\w*|precepts?|elder)\b', re.I)
OLD_NAMES = re.compile(r'life manager|everfocus|ai ajahn|your own twin', re.I)
FOUNDER = {'anicca123456', 'anicca.jp.videos', 'monk.mujo', 'daisuke-narita', 'everfocus-labs', '@impermanence-x4u'}


def read_queue(text):
    """Rows of the posting calendar: ``| 12/24 08:15 | instagram | account | owner | opening words | ...``."""
    rows = []
    for line in text.splitlines():
        cells = [html.unescape(c.strip()) for c in line.strip().strip('|').split('|')]
        if len(cells) >= 5 and re.fullmatch(r'\d\d/\d\d \d\d:\d\d', cells[0]):
            rows.append({'at': cells[0], 'channel': cells[1], 'account': cells[2], 'opens': cells[4]})
    return rows


def check_queue(rows):
    """Only the opening words are in the calendar, so this finds posts to look at, not posts to delete."""
    ours = [r for r in rows if r['account'] not in FOUNDER]
    where = defaultdict(set)
    for r in rows:
        where[r['opens'].casefold()].add(r['account'])
    return {'posts': len(rows), 'teaching_accounts': len(ours),
            'open_with_a_teaching': sum(bool(TEACHES.search(r['opens'])) for r in ours),
            'same_words_on_several_accounts': sum(len(a) > 1 for a in where.values()),
            'old_names': sum(bool(OLD_NAMES.search(r['opens'])) for r in rows)}


def check_day(done, wrote_to_us, answered, practised=None, practised_last_week=None):
    """``done`` counts each kind of work today. A number nobody measured stays ``None``, never zero."""
    if min(wrote_to_us, answered, *(done.get(k, 0) for k in DAILY)) < 0 or answered > wrote_to_us:
        raise ValueError('counts cannot be negative, and we cannot answer more people than wrote')
    left = [f'answer {wrote_to_us - answered} people'] if answered < wrote_to_us else []
    left += [what for kind, what in DAILY.items() if not done.get(kind)]
    known = practised is not None and practised_last_week
    return {'finished': not left, 'next': left[0] if left else None, 'left': left,
            'weekly_growth': round(practised / practised_last_week - 1, 3) if known else None}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--calendar', help='posting calendar in Markdown')
    p.add_argument('--day', help='JSON file with the arguments of check_day')
    a = p.parse_args()
    if not a.calendar and not a.day:
        p.error('give --calendar, --day or both')
    out = {}
    if a.calendar:
        with open(a.calendar, encoding='utf-8') as f:
            rows = read_queue(f.read())
        if not rows:
            sys.exit('no scheduled posts found: the calendar is empty or its layout changed')
        out['queue'] = check_queue(rows)
    if a.day:
        with open(a.day, encoding='utf-8') as f:
            out['day'] = check_day(**json.load(f))
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
