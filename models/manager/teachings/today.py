"""One teaching a day for every surface: app, slides, short video, live stream, article.

    python3 -m models.manager.teachings.today --date 2026-12-28 --lang ja

The words are the ones already in the app (daily-words.json). A week keeps one
theme, a day keeps one teaching, and every post carries that teaching's id so the
results of different formats can be compared. Writers still write each piece.
"""
import argparse
from datetime import date
import json
from pathlib import Path
import re

from . import CREDIT, _index

WORDS = Path(__file__).resolve().parents[3] / 'apps/mobile/anicca-ios/aniccaios/V13/daily-words.json'
THEMES = ('clinging', 'worry', 'anger', 'regret', 'lonely')
LANGS = ('ja', 'en', 'es', 'fr', 'de', 'pt-BR')
FORMATS = {
    'app': 'The notification and the chat show the words as they are.',
    'slides': 'An everyday scene, the teaching, how it looks today, the practice, then the app. One idea per card.',
    'short_video': 'Open on the everyday scene. One teaching, one practice, under 30 seconds.',
    'live': 'Tell the scene, give the teaching, practise together, then take questions on this theme.',
    'article': 'Explain the source passage, separate it from our own advice, and end with the practice.',
}
# Our words are paraphrases, so no post may present them as the Buddha's own speech.
_CLAIM = re.compile(r'ブッダ(?:は|が)(?:こう)?(?:言|語|説)|釈迦(?:は|が)(?:言|語)|(?:the )?buddha (?:said|says)|- ?buddha\b|'
                    r'el buda dijo|le bouddha a dit|(?:der )?buddha sagte|o buda disse', re.I)


def words():
    return json.loads(WORDS.read_text(encoding='utf-8'))


# The collection holds these two suttas twice; our file keeps the first copy.
SAME = {'snp1.8': 'kp9', 'snp2.4': 'kp5'}


def uid(ref):
    collection, number = ref.split(' ', 1)
    found = collection.lower() + number
    return SAME.get(found, found)


def brief(day, lang):
    if lang not in LANGS:
        raise ValueError('unknown language: %s' % lang)
    rows = words()
    # Monday 5 January 1970 starts week zero.
    week, weekday = divmod(day.toordinal() - date(1970, 1, 5).toordinal(), 7)
    theme = THEMES[week % len(THEMES)]
    teaching = [r for r in rows if r['theme'] == theme][weekday]
    practice = [r for r in rows if r['theme'] == 'aware'][weekday]
    source = ' '.join(r[0] for r in _index().execute('SELECT text FROM p WHERE uid = ? ORDER BY rowid', (uid(teaching['ref']),)))
    return {'date': day.isoformat(), 'lang': lang, 'theme': theme, 'teaching_id': teaching['id'], 'ref': teaching['ref'],
            'words': teaching[lang], 'practice': practice[lang], 'practice_ref': practice['ref'],
            'source_excerpt': source[:1200], 'source_credit': CREDIT, 'formats': FORMATS}


def problems(post):
    """Why a post does not belong to the shared teaching. An empty list means it can go to review."""
    known = {r['id']: r for r in words()}
    teaching = known.get(post.get('teaching_id'))
    text = post.get('text') or ''
    if teaching is None:
        return ['no known teaching_id']
    found = []
    number = teaching['ref'].split(' ', 1)[1]
    shown = teaching['ref'] in text or (teaching['ref'].startswith('Dhp ') and
                                        re.search(r'(?:法句経|ダンマパダ|Dhammapada|Dhp)\D{0,3}%s(?!\d)' % re.escape(number), text))
    if not shown:
        found.append('source %s is not shown' % teaching['ref'])
    if _CLAIM.search(text):
        found.append("our wording is presented as the Buddha's own speech")
    if post.get('lang') not in LANGS:
        found.append('unknown language')
    return found


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--date', type=date.fromisoformat, required=True)
    p.add_argument('--lang', choices=LANGS, default='ja')
    a = p.parse_args()
    print(json.dumps(brief(a.date, a.lang), ensure_ascii=False, indent=1))
