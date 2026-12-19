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
OUTPUTS = ("home", "interview", "question", "future", "share", "voice", "chat-submit")
CLOSE_VOICE = {"ja": "閉じる", "en": "Close", "es": "Cerrar", "fr": "Fermer", "de": "Schließen", "pt-BR": "Fechar"}
CLOSE_MENU = {"ja": "閉じる", "en": "Done", "es": "Listo", "fr": "Terminé", "de": "Fertig", "pt-BR": "Concluído"}
VOICE_CONSENT = {"ja": "同意して通話", "en": "Allow and call", "es": "Aceptar y llamar",
                 "fr": "Accepter et appeler", "de": "Zustimmen und anrufen", "pt-BR": "Aceitar e ligar"}
LEGACY_VOICE_IDS = ("v13-duet-style", "v13-duet-language", "v13-duet-live-stop", "v13-chat-dictate")
LEGACY_VOICE_TEXT = r".*(Anicca picks|Start live conversation|Type and play manually|30 seconds of on-device dictation).*"

def wait(i, ms=12000):
    return f'- extendedWaitUntil: {{ visible: {{ id: "{i}" }}, timeout: {ms} }}\n'

def tap(i):
    return f'- tapOn: {{ id: "{i}", retryTapIfNoChange: false }}\n'

def invisible(i):
    return f'- assertNotVisible: {{ id: "{i}" }}\n'

def shot(lang, stage):
    if stage not in OUTPUTS: raise ValueError(stage)
    return f'- takeScreenshot: {lang}-{stage}\n'


def visible_text(label, exact=True):
    regex = "^" + re.escape(label) + "$" if exact else ".*" + re.escape(label) + ".*"
    return '- extendedWaitUntil: { visible: { text: ' + json.dumps(regex, ensure_ascii=False) + ' }, timeout: 15000 }\n'

def negative_voice():
    return ''.join(invisible(i) for i in LEGACY_VOICE_IDS) + '- assertNotVisible: { text: ' + json.dumps(LEGACY_VOICE_TEXT) + ' }\n'

def text_tap(label):
    return "- tapOn: { text: " + json.dumps("^" + re.escape(label) + "$", ensure_ascii=False) + ", retryTapIfNoChange: false }\n"

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for lang, labels in LABELS.items():
    # Normal Welcome -> AI consent. Diagnostic intake and paywall flags are never passed.
    flow = ('appId: ai.anicca.app.ios\nname: R02 UI acceptance ' + lang + '\n---\n'
            '- launchApp:\n    clearState: true\n    clearKeychain: true\n'
            '    permissions: { all: deny }\n'
            f'    arguments: {{ uiTesting: "true", UITESTING: "true", ANICCA_LANG: {lang} }}\n')
    flow += wait("v13-s00-continue", 30000) + tap("v13-s00-continue")
    flow += wait("v13-consent-agree", 22000) + invisible("v13-s15-input") + invisible("v13-paywall-real")
    flow += invisible("paywall-entry-continue") + invisible("paywall-plan-cta") + tap("v13-consent-agree")
    flow += wait("v13-chat-input", 30000) + wait("v13-chat-first-message") + wait("v13-muse-header") + wait("v13-voice-call")
    flow += invisible("v13-tab-3") + invisible("v13-gate") + invisible("v13-chat-limit")
    for idx, label in zip(DOCK, labels):
        text = json.dumps("^" + re.escape(label) + "$", ensure_ascii=False)
        flow += f'- assertVisible: {{ id: "v13-tab-{idx}", text: {text} }}\n'
    flow += shot(lang, "home")
    flow += tap("v13-tab-1") + wait("v13-ivtab-start") + shot(lang, "interview")
    flow += tap("v13-ivtab-start") + wait("v13-iv-next") + wait("v13-iv-exit") + shot(lang, "question")
    flow += tap("v13-iv-exit") + wait("v13-ivtab-start") + invisible("v13-iv-next")
    flow += tap("v13-tab-2") + wait("v13-future-title")
    flow += invisible("v13-future-routine") + invisible("v13-future-goal") + shot(lang, "future")
    flow += tap("v13-tab-4") + wait("v13-growth-share") + shot(lang, "share")
    flow += tap("v13-tab-0") + wait("v13-chat-input") 
    flow += tap("v13-menu-button") + wait("v13-research-consent")
    flow += '- assertVisible: { id: "v13-research-consent", checked: false }\n'
    flow += invisible("v13-menu-goal") + invisible("v13-menu-goal-save") + invisible("v13-duet-open")
    flow += text_tap(CLOSE_MENU[lang]) + wait("v13-chat-input")
    # First-use has a direct purpose disclosure and one affirmative action, never the old formatter or pickers.
    flow += tap("v13-voice-call") + wait("v13-duet-live-start")
    flow += visible_text("OpenAI", exact=False) + visible_text(VOICE_CONSENT[lang]) + negative_voice()
    flow += shot(lang, "voice")
    # This offline UI check does not grant live transmission consent or microphone access.
    flow += text_tap(CLOSE_VOICE[lang]) + wait("v13-chat-input")
    flow += tap("v13-chat-input") + '- inputText: "Preview chat check"\n' + wait("v13-chat-send")
    flow += invisible("v13-gate") + invisible("v13-chat-limit") + tap("v13-chat-send")
    # A real user bubble and a cleared draft demonstrate submission even in
    # isolated mode. This explicitly does not assert a fake or real reply.
    flow += '- extendedWaitUntil: { visible: { text: "^Preview chat check$" }, timeout: 10000 }\n'
    flow += invisible("v13-chat-send") + invisible("v13-gate") + invisible("v13-chat-limit")
    flow += shot(lang, "chat-submit")
    (out / (lang + "-ui.yaml")).write_text(flow, encoding="utf-8")

