"""Speak lines.json in a designed voice: ``python3 designed_voice.py OUT [NAME ...]``.

The voices in voices/ were designed from a written description with Qwen3-TTS (Apache-2.0), not copied from a person.
japanese-3.flac is the old monk the founder asked to keep in reserve; voice.py makes the Japanese voice in use.
A Japanese voice cloned into English keeps a Japanese accent, so English needs a voice designed in English.
Needs ``pip install qwen-tts`` and ffmpeg. Writes OUT/<clip><n>.mp3 and OUT/v.json.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SAID = ('言い返す言葉が、もう口まで来ているね。熱い炭を、投げようとしている。先に焼けるのは、その手だよ。'
        '息をひとつ。手を、ひらいてごらん。')
# spoken form, where the written form would be misread
SAY = {'AI': 'エーアイ', '一言': 'ひとこと', '冷めて': 'さめて', '何に、': 'なにに、', '伏せて': 'ふせて',
       '追う人': 'おう人', 'Anicca': 'Ahneecha', 'an AI': 'an A.I.'}


def spoken(text):
    for written, said in SAY.items():
        text = text.replace(written, said)
    return text


def limit(text):
    """Most sound tokens a line may take (12.5 a second), so a run that never ends is cut off."""
    return int(12.5 * (4 + len(text) * (.12 if text.isascii() else .42)))


def main():
    import soundfile
    import torch
    from qwen_tts import Qwen3TTSModel

    out, names = sys.argv[1], sys.argv[2:]
    os.makedirs(out, exist_ok=True)
    with open(f'{HERE}/lines.json', encoding='utf-8') as f:
        clips = json.load(f)
    model = Qwen3TTSModel.from_pretrained(os.environ.get('ELDER_VOICE_MODEL', 'Qwen/Qwen3-TTS-12Hz-1.7B-Base'),
                                          device_map='cuda' if torch.cuda.is_available() else 'cpu',
                                          dtype=torch.bfloat16)
    voice = model.create_voice_clone_prompt(ref_audio=f'{HERE}/voices/japanese-3.flac', ref_text=SAID)
    path = f'{out}/v.json'
    seconds = {}
    if os.path.exists(path):
        with open(path) as f:
            seconds = json.load(f)
    for name in names or clips:
        lines = [spoken(text) for text in clips[name]]
        torch.manual_seed(5)
        sounds, rate = model.generate_voice_clone(text=lines, language=['English' if name.endswith('_en') else 'Japanese'] * len(lines),
                                                  voice_clone_prompt=voice,
                                                  max_new_tokens=max(map(limit, lines)))
        seconds[name] = []
        for n, sound in enumerate(sounds):
            soundfile.write(f'{out}/{name}{n}.wav', sound, rate)
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', f'{out}/{name}{n}.wav', '-af',
                            'loudnorm=I=-18:TP=-2', '-ar', '44100', '-ac', '1', '-b:a', '80k',
                            f'{out}/{name}{n}.mp3'], check=True)
            seconds[name].append(round(len(sound) / rate, 1))
        print(name, seconds[name], flush=True)
        with open(path, 'w') as f:
            json.dump(seconds, f)


if __name__ == '__main__':
    main()
