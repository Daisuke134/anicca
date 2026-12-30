"""The elder's lines for the app: ``python3 app_voice.py en|es|fr|de|pt-BR IN.json OUT``. IN.json is ``{"name": "text"}``.

The voice is the elder that is in the app: cloned with Qwen3-TTS (Apache-2.0) from voices/elder-1227-en.flac, a voice designed from a
written description and not copied from a person. pitch.py listens to every line, and a line in another voice is never handed over.
``ja`` makes the earlier monk (VOICEVOX:麒ヶ島宗麟, speaker 53, engine on port 50021) and only runs with EARLIER_MONK=1, for comparisons:
the app's Japanese lines are made with anicca-ops team/growth/elder-agent/voice/add_lines.py.
Needs ffmpeg. Existing files in OUT are kept, so a stopped run goes on.
"""
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request

import numpy as np

import pitch
import voice

ENGINE = os.environ.get('VOICEVOX_URL', 'http://127.0.0.1:50021')
SPEAKER = 53
CLEAR, TRIES = .93, 6  # a line is spoken again until it is heard as written, at most this often
# what voices/elder-1227-en.flac says
ELDER_SAID = ('There you are. I am Ahneecha, an A.I. elder who speaks from the teachings of the Buddha. Today, let us put down just one thing.'
              ' One breath. There. Well done.')
# a little warmth and a small room, then even loudness
ROOM = ('equalizer=f=220:t=q:w=1:g=2,equalizer=f=6500:t=q:w=1:g=-3,aecho=0.9:0.5:28|47:0.10|0.06,'
        'loudnorm=I=-18:TP=-2')
# spoken form, where the engine misreads the written form
SAY = {
    '仏の教え': 'ほとけの教え', '取る」の間': '取る」のあいだ', '弦': 'げん', '開いているから': 'あいているから',
    '怒り': 'いかり', '杯': 'さかずき', '何のために': 'なんのために', '何が苦しかった': 'なにが苦しかった',
    '二口目': 'ふたくちめ', 'ひと口目': 'ひとくちめ', '一滴': 'いってき', '二つを': 'ふたつを', '五つ': 'いつつ',
    '十回だけ': 'じゅっかいだけ', '今日': 'きょう', '明日': 'あした', '昨日': 'きのう', 'AI': 'エーアイ', '戒は': 'かいは',
    '十日': 'とおか', 'お腹': 'おなか', '慈しみ': 'いつくしみ', 'ひと言': 'ひとこと', '伏せて': 'ふせて',
    '林の葉は': 'ハヤシノハワ', '手の中の葉': 'てのなかのは', '射る': 'いる', '射なく': 'いなく', '鐘': 'かね', '着いた': 'ついた',
    '空だ': 'カラだ', '空に': 'カラに', '一歩': 'いっぽ', '……': '、', '「': '', '」': '',
}


def call(path, body=None, **query):
    data = b'' if body is None else json.dumps(body).encode()
    request = urllib.request.Request(f'{ENGINE}{path}?{urllib.parse.urlencode(query)}', data=data,
                                     headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=120) as answer:
        return answer.read()


def reading(text):
    for written in sorted(SAY, key=len, reverse=True):
        text = text.replace(written, SAY[written])
    return text


def japanese(lines, out):
    for name, text in lines.items():
        query = json.loads(call('/audio_query', text=reading(text), speaker=SPEAKER))
        query.update(speedScale=.92, intonationScale=1.12, pauseLengthScale=1.45, prePhonemeLength=.12,
                     postPhonemeLength=.35, outputSamplingRate=24000, volumeScale=1.1)
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', '-', '-af', ROOM, '-ar', '24000', '-ac', '1',
                        f'{out}/{name}.wav'], input=call('/synthesis', query, speaker=SPEAKER), check=True)
        print(name, query['kana'], flush=True)  # read this: a wrong reading shows here


LANGUAGES = {'en': 'English', 'es': 'Spanish', 'fr': 'French', 'de': 'German', 'pt-BR': 'Portuguese', 'ko': 'Korean'}
NAME = {'en': 'Ahneecha', 'es': 'Anicha', 'fr': 'Anitcha', 'de': 'Anitscha', 'pt-BR': 'Anitcha', 'ko': '아니짜'}  # how Anicca is said


def spoken(text, lang):
    if lang == 'en':
        return voice.spoken(text, 'en')
    out = text.replace('Anicca', NAME[lang])
    return out.replace('AI', '에이아이') if lang == 'ko' else out


def number(cpuinfo):
    """Half precision only where the processor has it: without it one shard ran three hours instead of ten minutes."""
    return 'bfloat16' if 'avx512_bf16' in cpuinfo else 'float32'


def judged(result, sound, rate, lang):
    """The right words in another person's voice are not the elder. On 2026-12-30 194 of 237 Korean lines were a deep man (146 Hz),
    and only their words had been checked. Such a line counts as not heard, so it is said again."""
    at = np.arange(0, len(sound), rate / pitch.RATE)
    why = pitch.elder(np.interp(at, np.arange(len(sound)), sound), lang)
    return dict(result, same=0, voice=why) if why else result


def cloned(lines, out, lang):
    import soundfile
    import torch
    from qwen_tts import Qwen3TTSModel

    from app_lines import ear

    cpuinfo = open('/proc/cpuinfo').read() if os.path.exists('/proc/cpuinfo') else ''
    model = Qwen3TTSModel.from_pretrained(os.environ.get('ELDER_VOICE_MODEL', 'Qwen/Qwen3-TTS-12Hz-0.6B-Base'),
                                          device_map='cuda' if torch.cuda.is_available() else 'cpu',
                                          dtype=torch.bfloat16 if torch.cuda.is_available() else getattr(torch, number(cpuinfo)))
    ref = dict(ref_audio=f'{voice.HERE}/voices/elder-1227-en.flac', ref_text=ELDER_SAID)
    # The reference speaks English. When a line comes out with its accent, only the voice itself is taken from it.
    prompts = [model.create_voice_clone_prompt(**ref), model.create_voice_clone_prompt(**ref, x_vector_only_mode=True)]
    hear, best = ear(lang), {}
    todo = sorted(lines, key=lambda name: len(lines[name]))
    for attempt in range(TRIES):
        for start in range(0, len(todo), 6):
            batch = todo[start:start + 6]
            texts = [spoken(lines[name], lang) for name in batch]
            torch.manual_seed(5 + attempt)
            sounds, rate = model.generate_voice_clone(text=texts, language=[LANGUAGES[lang]] * len(batch),
                                                      voice_clone_prompt=prompts[attempt % 2],
                                                      max_new_tokens=max(int(12.5 * (4 + len(t) * (.12 if t.isascii() else .35))) for t in texts))
            for name, sound in zip(batch, sounds):
                soundfile.write(f'{out}/{name}.try.wav', sound, rate)
                result = judged(hear(f'{out}/{name}.try.wav', lines[name], spoken(lines[name], lang)), sound, rate, lang)
                if name not in best or result['same'] > best[name]['same']:
                    best[name] = dict(result, attempt=attempt)
                    os.replace(f'{out}/{name}.try.wav', f'{out}/{name}.wav')
                else:
                    os.remove(f'{out}/{name}.try.wav')
                print(attempt, best[name]['same'], name, '|', lines[name], '|', best[name]['heard'], flush=True)
        todo = [name for name in todo if best[name]['same'] < CLEAR]
        if not todo:
            break
    with open(f'{out}/heard.json', 'w', encoding='utf-8') as f:
        json.dump(best, f, ensure_ascii=False, indent=1)
    print('still unclear', todo)
    for name in [n for n in todo if best[n].get('voice')]:  # never hand over a stranger's voice: a missing line is noticed, a wrong voice is not
        print('NOT THE ELDER', name, best[name]['voice'])
        os.remove(f'{out}/{name}.wav')


def main():
    lang, source, out = sys.argv[1:4]
    if lang == 'ja' and not os.environ.get('EARLIER_MONK'):
        raise SystemExit("ja here is the earlier monk, not the app's elder: see the top of this file")
    os.makedirs(out, exist_ok=True)
    with open(source, encoding='utf-8') as f:
        lines = {k: v for k, v in json.load(f).items() if not os.path.exists(f'{out}/{k}.wav')}
    japanese(lines, out) if lang == 'ja' else cloned(lines, out, lang)


if __name__ == '__main__':
    main()
