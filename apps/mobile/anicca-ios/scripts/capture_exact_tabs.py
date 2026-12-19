#!/usr/bin/env python3
"""Render a native-screen evidence check from the pinned app's real onboarding."""
import json
from pathlib import Path
import re
import sys

LABELS = {
    "ja": ("ホーム", "面談", "これから", "紹介"),
    "en": ("Home", "Interview", "Future", "Share"),
    "es": ("Inicio", "Entrevista", "Futuro", "Invitar"),
    "fr": ("Accueil", "Entretien", "Futur", "Partage"),
    "de": ("Start", "Gespräch", "Zukunft", "Teilen"),
    "pt-BR": ("Início", "Entrevista", "Futuro", "Indicar"),
}
DOCK = (0, 1, 2, 4)
OUTPUTS = ("home", "interview", "question", "future", "share", "voice")
source = Path("maestro/gate/_gate_onboarding_to_paywall.yaml").read_text()
setup = source.split("\n---\n", 1)[1]
assert setup.count("ANICCA_LANG: en") == 1
assert setup.count('    arguments:\n') == 1
assert setup.count('inputText: "Daisuke"') == 1
assert setup.count('inputText: "Wake up on time"') == 1
setup = (setup.replace('    arguments:\n', '    permissions: { all: deny }\n    arguments:\n      UITESTING: "true"\n', 1)
              .replace('inputText: "Daisuke"', 'inputText: "Preview"')
              .replace('inputText: "Wake up on time"', 'inputText: "Take a breath"'))

def wait(i, ms=12000):
    return f'- extendedWaitUntil: {{ visible: {{ id: "{i}" }}, timeout: {ms} }}\n'

def tap(i):
    return f'- tapOn: {{ id: "{i}", retryTapIfNoChange: false }}\n'

def invisible(i):
    return f'- assertNotVisible: {{ id: "{i}" }}\n'

def shot(lang, stage):
    assert stage in OUTPUTS
    return f'- takeScreenshot: {lang}-{stage}\n'

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for lang, labels in LABELS.items():
    flow = 'appId: ai.anicca.app.ios\nname: Exact native screens ' + lang + '\n---\n'
    flow += setup.replace("ANICCA_LANG: en", "ANICCA_LANG: " + lang)
    flow += invisible("paywall-entry-continue") + wait("v13-consent-agree") + tap("v13-consent-agree")
    flow += wait("v13-chat-input", 30000) + wait("v13-muse-header") + wait("v13-voice-call")
    flow += invisible("v13-tab-3") + invisible("v13-gate") + invisible("v13-chat-limit")
    for idx, label in zip(DOCK, labels):
        # Require localized accessibility labels, not simply a nonempty PNG.
        text = json.dumps("^" + re.escape(label) + "$", ensure_ascii=False)
        flow += f'- assertVisible: {{ id: "v13-tab-{idx}", text: {text} }}\n'
    flow += shot(lang, "home")
    flow += tap("v13-tab-1") + wait("v13-ivtab-start") + shot(lang, "interview")
    flow += tap("v13-ivtab-start") + wait("v13-iv-next") + wait("v13-iv-exit") + shot(lang, "question")
    flow += tap("v13-iv-exit") + wait("v13-ivtab-start") + invisible("v13-iv-next")
    flow += tap("v13-tab-2") + wait("v13-future-routine") + shot(lang, "future")
    flow += tap("v13-tab-4") + wait("v13-growth-share") + shot(lang, "share")
    flow += tap("v13-tab-0") + wait("v13-chat-input") + tap("v13-voice-call") + wait("v13-duet-live-start")
    flow += invisible("v13-duet-style") + invisible("v13-duet-live-stop") + shot(lang, "voice")
    flow += tap("v13-voice-close") + wait("v13-chat-input")
    flow += tap("v13-chat-input") + '- inputText: "Hello"\n' + wait("v13-chat-send")
    flow += invisible("v13-gate") + invisible("v13-chat-limit")
    # Leave the text drafted. A real reply needs a separately authorized backend.
    (out / (lang + ".yaml")).write_text(flow, encoding="utf-8")
