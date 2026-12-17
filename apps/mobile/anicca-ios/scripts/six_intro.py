"""Render localized simulator checks from the two shipping Maestro journeys."""
import hashlib
import json
from pathlib import Path
import re
import sys

HEADINGS = {
    "ja": ('はじめる', 'どう始めますか?', 'プレミアムで、アニッチャと\nもっと話せます', 'トライアル終了前に\nいつお知らせしますか?'),
    "en": ('Get started', 'How shall we start?', 'With Premium, keep talking\nwith Anicca', 'When should we remind you\nbefore your trial ends?'),
    "es": ('Empezar', '¿Cómo empezamos?', 'Habla más con Anicca con Premium', '¿Cuándo quieres que te avisemos\nantes de que termine la prueba?'),
    "fr": ('Commencer', 'Comment commencer ?', 'Échangez davantage avec Anicca grâce à Premium', 'Quand souhaitez-vous un rappel\navant la fin de votre essai ?'),
    "de": ('Los geht’s', 'Wie möchtest du starten?', 'Mit Premium länger mit Anicca chatten', 'Wann möchtest du vor dem Ende\ndeines Tests erinnert werden?'),
    "pt-BR": ('Começar', 'Como vamos começar?', 'Converse mais com a Anicca com o Premium', 'Quando quer receber um lembrete\nantes do fim do teste?'),
}


def gate(name, digest):
    data = (Path(__file__).resolve().parents[1] / 'maestro/gate' / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Review updated journey: {name}")
    return data.decode().splitlines(keepends=True)


def flow(lang):
    intro = gate('_gate_onboarding_to_paywall.yaml',
                 'adffb1c174a41fdb2c69749ae1ad5a4594c090ae0e444adbe0d8ee3294a6ed6b')
    plans = gate('02-paywall-plans.yaml',
                 '9bf1b0ca8f233b293e6a81d19ed384ee584943df13f493671d4a277859d432d2')
    # Skip notifications, using a synthetic name and the same choices as Gate 02.
    steps = (intro[4:7] + ['    permissions: { all: deny }\n'] + intro[7:9] +
             ['      UITESTING: "true"\n'] + [f'      ANICCA_LANG: {lang}\n'] + intro[18:31] +
             ['- inputText: "Alex"\n'] + intro[32:35] +
             [line.replace('s02-continue', 's02-skip') for line in intro[35:39]] +
             intro[46:48] + intro[49:] + plans[12:30])
    text = ''.join(steps)
    for stage, heading in zip(('welcome', 'entry', 'compare', 'reminder'), HEADINGS[lang]):
        pattern = r'\s+'.join(re.escape(line).replace(r'\ ', ' ') for line in heading.splitlines())
        check = '- waitForAnimationToEnd\n- assertVisible:\n    text: ' + json.dumps(
            '^' + pattern + '$', ensure_ascii=False) + '\n'
        if stage == 'reminder':
            check += '- assertVisible: { id: "paywall-reminder-1" }\n- assertVisible: { id: "paywall-reminder-2" }\n'
        check += f'- takeScreenshot: {lang}-{stage}\n'
        if stage == 'reminder':
            text += check
        else:
            ident = 'v13-s00' if stage == 'welcome' else 'paywall-' + stage
            tap = f'- tapOn:\n    id: "{ident}-continue"'
            assert text.count(tap) == 1
            text = text.replace(tap, check + tap)
    return text


if __name__ == '__main__':
    for code in HEADINGS:
        (Path(sys.argv[1]) / f'{code}.yaml').write_text(flow(code))
