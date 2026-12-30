"""Build data/teachings.json from F. Max Müller's 1881 public-domain Dhammapada.
Raw file: scripts/raw-dhp-muller/pg2017.txt (Project Gutenberg eBook #2017).
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, 'raw-dhp-muller', 'pg2017.txt')
OUT = os.path.join(HERE, '..', 'data', 'teachings.json')

CHAPTERS = [
    ('Pairs', 'pairs'), ('Diligence', 'diligence'), ('The Mind', 'the mind'),
    ('Flowers', 'flowers'), ('The Fool', 'the fool'), ('The Astute', 'the astute'),
    ('The Perfected Ones', 'the perfected ones'), ('The Thousands', 'the thousands'),
    ('Wickedness', 'wickedness'), ('The Rod', 'the rod'), ('Old Age', 'old age'),
    ('The Self', 'the self'), ('The World', 'the world'), ('The Buddhas', 'the buddhas'),
    ('Happiness', 'happiness'), ('The Beloved', 'the beloved'), ('Anger', 'anger'),
    ('Stains', 'stains'), ('The Just', 'the just'), ('The Path', 'the path'),
    ('Miscellaneous', 'miscellaneous'), ('Hell', 'hell'), ('Elephants', 'elephants'),
    ('Craving', 'craving'), ('Mendicants', 'mendicants'), ('Brahmins', 'brahmins'),
]

def collect():
    raw = open(RAW, encoding='utf-8').read()
    body = raw[:raw.index('*** END OF THE PROJECT GUTENBERG')]
    verses, chapter_i, current, lines = {}, -1, None, []
    def flush():
        nonlocal current, lines
        if current is not None:
            text = re.sub(r'\s+', ' ', ' '.join(lines)).strip()
            if not text:
                raise ValueError(f'empty verse {current[0]}')
            for n in current:
                if n in verses:
                    raise ValueError(f'duplicate verse {n}')
                verses[n] = (chapter_i, text)
        current, lines = None, []
    for line in body.splitlines():
        if re.match(r'^Chapter\s+[IVXL]+\.\s+', line):
            flush()
            chapter_i += 1
            continue
        m = re.match(r'^(\d+)(?:,\s*(\d+))?\.\s+(.*)$', line)
        if m and chapter_i >= 0:
            flush()
            current = [int(m.group(1))] + ([int(m.group(2))] if m.group(2) else [])
            lines = [m.group(3).strip()]
        elif current is not None:
            if line.strip():
                lines.append(line.strip())
            else:
                flush()
    flush()
    if chapter_i != len(CHAPTERS) - 1:
        raise ValueError(f'expected {len(CHAPTERS)} chapters, got {chapter_i + 1}')
    missing = [n for n in range(1, 424) if n not in verses]
    if missing:
        raise ValueError(f'missing verses: {missing[:10]}')
    return verses

def build():
    verses = collect()
    out = []
    for n in range(1, 424):
        chapter_i, text = verses[n]
        chapter, tag = CHAPTERS[chapter_i]
        out.append({
            'id': f'dhp{n}', 'title': f'Dhammapada {n} ({chapter})', 'collection': 'Dhammapada',
            'chapter': chapter, 'teacher': 'The Buddha (attributed)',
            'translator': 'F. Max Müller', 'text': text, 'tags': [tag],
            'source_url': 'https://www.gutenberg.org/ebooks/2017',
            'license': 'Public domain (F. Max Müller, 1881; Project Gutenberg eBook #2017)',
        })
    return {
        'schema_version': 'anicca.monk-teachings.v1', 'count': len(out),
        'sources': [{'name': 'Project Gutenberg eBook #2017 (F. Max Müller, 1881)',
                     'url': 'https://www.gutenberg.org/ebooks/2017', 'license': 'Public domain'}],
        'teachings': out,
    }

if __name__ == '__main__':
    data = build()
    blob = json.dumps(data, ensure_ascii=False, indent=0)
    if 'Sujato' in blob or 'suttacentral' in blob.lower():
        raise ValueError('Sujato text found in Müller build')
    json.dump(data, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(data['teachings']))
