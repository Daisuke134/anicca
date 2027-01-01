"""Print a dedicated Japanese simulator flow from the existing real onboarding."""
from pathlib import Path

folder = Path(__file__).resolve().parent
capture = (folder / 'capture.yaml').read_text(encoding='utf-8')
marker = '- takeScreenshot: 15-chat-landing\n'
if capture.count(marker) != 1:
    raise SystemExit('Check the onboarding boundary before preparing a future comparison')
prefix, _ = capture.split(marker)
if prefix.count('v13-consent-agree') != 1 or 'v13-chat-input' not in prefix or 'v13-chat-send' in prefix:
    raise SystemExit('Expected consent and chat entry before any chat submission')
print(prefix + (folder / 'future-comparison.yaml').read_text(encoding='utf-8').split('---\n',1)[1], end='')
