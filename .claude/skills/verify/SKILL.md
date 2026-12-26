---
name: verify
description: "Check a change to Anicca by using it the way a person does and trying to break it: the elder walk prototype, the elder's voice and sermon clips, or the iPhone app. Use before saying such a change works. Not for changes to documents alone."
---
Run the part you changed. Say what you ran and what it showed; if it did not start, give the error.

**The playable elder** (`docs/mockups/elder-walk`)
1. `node docs/mockups/elder-walk/walk.js 0` and `node docs/mockups/elder-walk/walk.js 1` tap through every chapter in Japanese and English. They must end with `missing []` and `errors []`.
2. Look at the screens you changed at 390 px, light and dark, in both languages.
3. Try to break it: tap twice, change the language in the middle of a line, turn the sound off and on, leave a sit early.

**The elder's voice and clips** (`models/manager/teachings/elder_clip`)
1. Let Whisper write down every new line and compare it with `lines.json`. Speak a line again when it differs.
2. Watch the finished clip once with sound. The words, the picture and the voice must be the same teaching.
3. A machine score only throws bad takes away. The founder's ear chooses the voice.

**The iPhone app** (`apps/mobile/anicca-ios`)
1. There is no simulator on Linux. Use the `anicca-ios-build.yml` workflow and read its result and screenshots.
2. A mock-up is not proof that the app does it. Say which of the two you checked.
3. Notifications, the Lock Screen and the Dynamic Island count as checked only on a real iPhone.

Always: `python3 design/astryx/gate.py` for a screen, and [PRODUCT.md](../../../PRODUCT.md) for what the elder must never do.
