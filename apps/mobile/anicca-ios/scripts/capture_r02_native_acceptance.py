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
source = Path("maestro/gate/_gate_onboarding_to_paywall.yaml").read_text()
setup = source.split("\n---\n", 1)[1]
assert setup.count("ANICCA_LANG: en") == 1
assert setup.count('    arguments:\n') == 1
assert setup.count('inputText: "Daisuke"') == 1
# This is the historical path to step 15. The acceptance gate never fills
# that field; if it remains a hard requirement, waiting for consent must fail.
goal = '\n- extendedWaitUntil:\n    visible:\n      id: "v13-s15-input"'
if goal in setup:
    setup = setup.split(goal, 1)[0].rstrip() + "\n"
assert "v13-s15-input" not in setup and "Wake up on time" not in setup
setup = (setup.replace('    arguments:\n', '    clearState: true\n    permissions: { all: deny }\n    arguments:\n      UITESTING: "true"\n', 1)
              .replace('inputText: "Daisuke"', 'inputText: "Preview"'))

def wait(i, ms=12000):
    return f'- extendedWaitUntil: {{ visible: {{ id: "{i}" }}, timeout: {ms} }}\n'

def tap(i):
    return f'- tapOn: {{ id: "{i}", retryTapIfNoChange: false }}\n'

def invisible(i):
    return f'- assertNotVisible: {{ id: "{i}" }}\n'

def shot(lang, stage):
    assert stage in OUTPUTS
    return f'- takeScreenshot: {lang}-{stage}\n'


def start(lang, name, permissions="all: deny"):
    return (f"appId: ai.anicca.app.ios\nname: {name} {lang}\n---\n"
            f'- launchApp:\n    permissions: {{ {permissions} }}\n'
            f'    arguments: {{ uiTesting: "true", ANICCA_LANG: {lang} }}\n')
    
def text_tap(label):
    return "- tapOn: { text: " + json.dumps("^" + re.escape(label) + "$", ensure_ascii=False) + ", retryTapIfNoChange: false }\n"

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for lang, labels in LABELS.items():
    flow = 'appId: ai.anicca.app.ios\nname: R02 UI acceptance ' + lang + '\n---\n'
    flow += setup.replace("ANICCA_LANG: en", "ANICCA_LANG: " + lang)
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
    flow += text_tap("閉じる" if lang=="ja" else "Done") + wait("v13-chat-input")
    flow += tap("v13-voice-call") + wait("v13-duet-live-start") + invisible("v13-duet-style")
    flow += invisible("v13-duet-live-stop") + shot(lang, "voice")
    flow += tap("v13-voice-close") + wait("v13-chat-input")
    flow += tap("v13-chat-input") + '- inputText: "Preview chat check"\n' + wait("v13-chat-send")
    flow += invisible("v13-gate") + invisible("v13-chat-limit") + tap("v13-chat-send")
    # A real user bubble and a cleared draft demonstrate submission even in
    # isolated mode. This explicitly does not assert a fake or real reply.
    flow += '- extendedWaitUntil: { visible: { text: "^Preview chat check$" }, timeout: 10000 }\n'
    flow += invisible("v13-chat-send") + invisible("v13-gate") + invisible("v13-chat-limit")
    flow += shot(lang, "chat-submit")
    (out / (lang + "-ui.yaml")).write_text(flow, encoding="utf-8")

    voice = start(lang, "R02 simulator voice transition", "all: deny, microphone: allow, speech: allow")
    voice += wait("v13-chat-input") + tap("v13-voice-call") + wait("v13-duet-live-start")
    voice += invisible("v13-duet-style") + invisible("v13-duet-live-stop")
    voice += tap("v13-duet-live-start") + wait("v13-duet-live-stop", 10000)
    voice += f'- takeScreenshot: {lang}-voice-listening\n'
    voice += tap("v13-duet-live-stop") + wait("v13-duet-live-start")
    voice += tap("v13-voice-close") + wait("v13-chat-input")
    # A simulator must have no external microphone feed. Permission to use
    # the isolated simulated service does not authorize capturing real voices.
    (out / (lang + "-voice-state.yaml")).write_text(voice, encoding="utf-8")

    plans = start(lang, "R02 real storefront read-only plans")
    plans += wait("v13-chat-input") + tap("v13-menu-button") + wait("v13-menu-pro") + tap("v13-menu-pro")
    plans += wait("paywall-plan-annual", 60000) + wait("paywall-billed-amount")
    plans += "- runFlow:\n    when:\n      visible: { id: \"paywall-other-plans\" }\n    commands:\n      - tapOn: { id: \"paywall-other-plans\", retryTapIfNoChange: false }\n"
    plans += wait("paywall-plan-monthly") + wait("paywall-plan-cta")
    plans += "- scrollUntilVisible: { element: { id: \"paywall-restore\" }, direction: DOWN, timeout: 10000 }\n"
    plans += wait("paywall-restore")
    plans += f'- takeScreenshot: {lang}-real-plans\n'
    plans += wait("paywall-close-button") + tap("paywall-close-button") + wait("v13-chat-input")
    # Read-only presentation, offline run cannot pass this. Do not click
    # purchase, restore, plan selections, or approve authentication.
    (out / (lang + "-plans-view.yaml")).write_text(plans, encoding="utf-8")
