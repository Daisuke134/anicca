"""Render localized simulator checks from the two shipping Maestro journeys."""
import hashlib
import json
from pathlib import Path
import re
import shutil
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


def collect(root, lang):
    """Recover only the expected screenshots and bounded failure metadata."""
    count = 0
    for stage in ("welcome", "entry", "compare", "reminder"):
        shots = list((root / lang).rglob(f"{lang}-{stage}.png"))
        if len(shots) == 1 and shots[0].is_file() and not shots[0].is_symlink() and shots[0].stat().st_size:
            shutil.copyfile(shots[0], root / "screens" / shots[0].name)
            count += 1

    result = {"screens": count, "failed_command": None, "kind": "UNKNOWN"}
    allowed = {"assertConditionCommand", "tapOnElement", "launchAppCommand",
               "inputTextCommand", "runFlowCommand", "repeatCommand",
               "scrollUntilVisible", "waitForAnimationToEndCommand", "takeScreenshotCommand"}
    try:
        report, = (root / f"debug-{lang}").rglob("commands.json")
        for i, step in enumerate(json.loads(report.read_text()), 1):
            if step["metadata"]["status"] == "FAILED":
                result["failed_command"] = i
                kind, = step["command"]
                if kind in allowed:
                    result["kind"] = kind
                break
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return result


if __name__ == '__main__':
    if sys.argv[1] == "--collect":
        root = Path(sys.argv[2])
        results = {lang: collect(root, lang) for lang in HEADINGS}
        (root / "screens/diagnostics.json").write_text(json.dumps(results, indent=2))
        sys.exit(int(any(row["screens"] != 4 or row["failed_command"] is not None
                         for row in results.values())))
    for code in HEADINGS:
        (Path(sys.argv[1]) / f'{code}.yaml').write_text(flow(code))
