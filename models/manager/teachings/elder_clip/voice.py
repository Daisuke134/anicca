"""Speak lines.json with a local VOICEVOX engine: ``python3 voice.py OUT [URL]``.

Voice 53 is VOICEVOX:麒ヶ島宗麟; every video must keep that credit. Writes OUT/<clip><n>.mp3 and OUT/v.json.
"""
import io
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
# spoken form, where the written form would be misread.
SAY = {
    "今日": "きょう",
    "昨日": "きのう",
    "AIの": "エーアイの",
    "歩こう": "あるこう",
    "何かを": "なにかを",
    "足もと": "あしもと",
    "蝶": "ちょう",
    "踏んで": "ふんで",
    "開いたね": "ひらいたね",
    "伏せて": "ふせて",
    "得よう": "えよう",
    "叱ら": "しから",
    "その手": "そのて",
    "座り": "すわり",
    "寝る": "ねる",
    "人と": "ひとと",
    "口まで": "くちまで",
    "口の中": "くちのなか",
    "一言": "ひとこと",
    "一歩": "いっぽ",
    "舟": "ふね",
    "炭": "すみ",
    "冷めて": "さめて",
    "焼ける": "やける",
    "何に": "なにに",
    "先に": "さきに",
    "足は": "あしは",
    "右足": "みぎあし",
    "左足": "ひだりあし",
    "地面": "じめん"
}


def call(url, path, body=None, **query):
    data = b'' if body is None else json.dumps(body).encode()
    request = urllib.request.Request(f'{url}{path}?{urllib.parse.urlencode(query)}', data=data,
                                     headers={'Content-Type': 'application/json'})
    return urllib.request.urlopen(request, timeout=120).read()


def spoken(text):
    for written, said in SAY.items():
        text = text.replace(written, said)
    return text


def main():
    out, url = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'http://127.0.0.1:50021'
    os.makedirs(out, exist_ok=True)
    with open(f'{HERE}/lines.json', encoding='utf-8') as f:
        clips = json.load(f)
    seconds = {}
    for name, lines in clips.items():
        if name.endswith('_en'):  # VOICEVOX speaks Japanese only; designed_voice.py speaks English
            continue
        for n, text in enumerate(lines):
            q = json.loads(call(url, '/audio_query', text=spoken(text), speaker=53))
            q.update(speedScale=.92, intonationScale=1.12, pauseLengthScale=1.45, prePhonemeLength=.12,
                     postPhonemeLength=.35, outputSamplingRate=44100, volumeScale=1.1)
            sound = call(url, '/synthesis', q, speaker=53)
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', '-', '-af',
                            'equalizer=f=220:t=q:w=1:g=2,equalizer=f=6500:t=q:w=1:g=-3,'
                            'aecho=0.9:0.5:28|47:0.10|0.06,loudnorm=I=-18:TP=-2',
                            '-ar', '44100', '-ac', '1', '-b:a', '64k', f'{out}/{name}{n}.mp3'], input=sound, check=True)
            with wave.open(io.BytesIO(sound)) as w:
                seconds.setdefault(name, []).append(round(w.getnframes() / w.getframerate(), 1))
            print(name, n, q['kana'])
    with open(f'{out}/v.json', 'w') as f:
        json.dump(seconds, f)


if __name__ == '__main__':
    main()
