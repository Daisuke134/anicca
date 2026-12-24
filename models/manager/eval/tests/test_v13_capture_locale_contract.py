"""Error-discovery regression test (Run #48786400039): v13 capture flow must work in EN & JA."""

from pathlib import Path
import re
import subprocess
import textwrap

REPO_ROOT = Path(__file__).resolve().parents[4]
CAPTURE_YAML = (
    REPO_ROOT
    / "apps"
    / "mobile"
    / "anicca-ios"
    / "maestro"
    / "v13-live-capture"
    / "capture.yaml"
)
WORKFLOW = REPO_ROOT / ".github/workflows/anicca-v13-live-capture.yml"


def test_localized_capture_keeps_synthetic_name_and_all_checks(tmp_path):
    source = CAPTURE_YAML.read_text(encoding="utf-8")
    original = tmp_path / "maestro/v13-live-capture/capture.yaml"
    original.parent.mkdir(parents=True)
    original.write_text(source, encoding="utf-8")
    script = WORKFLOW.read_text().split("FLOW=../maestro/v13-live-capture/capture.yaml", 1)[1]
    translate = textwrap.dedent(script.split("cp config-source.txt", 1)[0])
    for lang, welcome in {"ja": "わたしはアニッチャ", "en": "I'm Anicca", "es": "Soy Anicca",
                          "fr": "Je m’appelle Anicca", "de": "Ich bin Anicca", "pt-BR": "Eu sou a Anicca"}.items():
        subprocess.run(["bash", "-eu", "-c", 'LANG_CODE=$1\n' + translate, "capture", lang],
                       cwd=tmp_path, check=True)
        rendered = original if lang == "ja" else original.with_name(f"capture-{lang}.yaml")
        flow = rendered.read_text(encoding="utf-8")
        assert '- inputText: "Sora"' in flow
        notice = flow.split("- takeScreenshot: 04-notification", 1)[1].split(
            '- extendedWaitUntil: { visible: { id: "v13-choice-25-34"', 1)[0]
        assert notice.strip() == '- tapOn: { id: "v13-s02-skip", retryTapIfNoChange: false }'
        assert f'- assertVisible: {{ text: "(?s){welcome}.*" }}' in flow
        assert flow.count("ANICCA_LANG: " + lang) == 2
        guest = flow.split("- takeScreenshot: 16b-chat-reply", 1)[1].split("- takeScreenshot: 17-chat-or-state", 1)[0]
        assert '- tapOn: { id: "v13-voice-call", retryTapIfNoChange: false }' in guest
        assert 'visible: { id: "v13-duet-sign-in" }' in guest
        assert '- assertNotVisible: { id: "v13-duet-live-start" }' in guest
        assert '- tapOn: { id: "v13-duet-' not in guest
        assert 'visible: { id: "v13-chat-input" }' in guest.split("- takeScreenshot: 16c-call-guest", 1)[1]
        assert re.findall(r"^- \w+", flow, re.M) == re.findall(r"^- \w+", source, re.M)


def test_reflection_is_visible_before_interview_or_first_send():
    flow = CAPTURE_YAML.read_text()
    home = flow.split("- takeScreenshot: 15-chat-landing", 1)[1]
    before_interview = home.split('id: "v13-iv-open"', 1)[0]
    assert 'id: "v13-tab-2"' in before_interview
    assert 'id: "v13-chat-add"' in before_interview
    assert "49-iv-banner" not in flow
    assert "inputText:" not in before_interview
    markers = ('id: "v13-practice-precept-0"', "57-practice", "瞑想", "善行",
               "57b-practice-counters", "direction: UP", "58-practice-chat-return",
               'id: "v13-chat-add"')
    offsets = [before_interview.index(marker) for marker in markers]
    assert offsets == sorted(offsets)


def test_practice_tab_checks_optional_reflection_and_returns_to_chat_before_share():
    future = CAPTURE_YAML.read_text().split('id: "v13-tab-2"', 1)[1]
    before, after = future.split('id: "v13-practice-open-chat"', 1)
    assert 'visible: { id: "v13-practice-date" }' in before
    for field in ("routine", "goal", "current", "preview"):
        assert f'- assertNotVisible: {{ id: "v13-future-{field}" }}' in before
    assert after.index('visible: { id: "v13-chat-input" }') < after.index('id: "v13-tab-4"')
    assert 'visible: { id: "v13-growth-share" }' in after


def test_v13_capture_has_no_required_ja_only_text_selectors():
    """Required tapOn/extendedWaitUntil text selectors must match EN too (prevents Run #48786400039)."""
    lines = CAPTURE_YAML.read_text(encoding="utf-8").splitlines()
    jp_re = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")
    offenders = []
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        # The translated welcome assertion is checked in every rendered flow above.
        if stripped.startswith('- assertVisible: { text: "(?s)わたしはアニッチャ') or "optional: true" in stripped:
            continue
        for match in re.finditer(r'text:\s*"([^"]+)"', stripped):
            selector = match.group(1)
            if jp_re.search(selector) and "|" not in selector:
                offenders.append((lineno, selector))
    assert not offenders, (
        f"Required Japanese-only text selector(s) break EN capture: {offenders}"
    )


def test_capture_uses_fresh_store_size_and_limits_public_artifacts():
    workflow = WORKFLOW.read_text()
    assert "simctl create" in workflow and "iPhone-15-Pro-Max" in workflow
    assert "15-chat-landing.png" in workflow and "16b-chat-reply.png" in workflow
    assert "1290" in workflow and "2796" in workflow
    assert "cp build.log" not in workflow
    artifacts = workflow.split("uses: actions/upload-artifact@v4", 1)[1]
    assert "apps/mobile/anicca-ios/out\n" not in artifacts
    assert "out/*.png" in artifacts and "out/capture.mp4" in artifacts
    assert "out/source.txt" in artifacts and ".log" not in artifacts
