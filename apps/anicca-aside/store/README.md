# Anicca Aside — store package

Everything needed to ship `apps/anicca-aside` to the Chrome Web Store, except the
outward submission itself (see the handoff in `LISTING.md`).

## Build and validate

```bash
cd apps/anicca-aside
python3 store/build_store_zip.py --check   # manifest, icons, no remote code; no writes
python3 store/build_store_zip.py           # writes store/dist/anicca-aside-<version>.zip + .sha256
node --test tests/*.test.mjs               # 14 tests, including the store package checks
```

The zip is not committed (`store/.gitignore`). It contains only runtime files:
`manifest.json`, `background.js`, `intervention_policy.js`, `sidepanel.html`,
`sidepanel.js`, `icons/icon-{16,32,48,128}.png`.

## Icons

`store/icons/icon.svg` is the source. The PNGs in `icons/` are rendered from it
with headless Chrome at each exact size; re-render after editing the SVG:

```bash
cd apps/anicca-aside
for n in 16 32 48 128; do
  google-chrome --headless=new --disable-gpu --hide-scrollbars \
    --default-background-color=00000000 --force-device-scale-factor=1 \
    --window-size=$n,$n --screenshot=icons/icon-$n.png \
    "file://$PWD/store/icons/render.html"
done
```

## Demo capture

`store/demo/record_demo.py` records the real extension:

```bash
cd apps/anicca-aside/store/demo
python3 record_demo.py    # needs Xvfb, google-chrome, ffmpeg, websocket-client
```

It starts Chrome on a virtual display, loads the unpacked extension over CDP,
opens `sample-page.html` and the extension's own `sidepanel.html` as two windows,
and captures 15 seconds. What the GIF shows and how it is produced:

- Opening: the panel beside a sample reading page.
- A real click on the panel's **Check now** button (no friction detected, so the
  panel stays quiet).
- Final frames: the 15-minute suggestion, computed live by importing the shipped
  `intervention_policy.js` and calling `decideAsideAction({dwellSeconds: 915})`.
  This part is accelerated for the demo; it is not 15 minutes of wall clock, and
  the click path in the panel cannot reach it without waiting 15 real minutes.

Chrome 137+ ignores the `--load-extension` command-line switch. The recorder
therefore launches with `--enable-unsafe-extension-debugging` and calls the CDP
`Extensions.loadUnpacked` method; Chrome 157 returns the extension id
`lbcpljncbmnndcebfhongaialgckekpp` for this checkout path. The GIF and screenshots
come from a real run, not a mock.

`anicca-aside-demo.mp4` and frame dumps are intermediates and are git-ignored; the
GIF and the two 1280x800 screenshots are committed.

## Contents

| Path | What it is |
|---|---|
| `build_store_zip.py` | Validation gate + deterministic zip builder |
| `icons/icon.svg` | Icon source |
| `demo/sample-page.html` | Sample page used in the capture |
| `demo/record_demo.py` | Reproducible 15 s capture |
| `demo/anicca-aside-demo.gif` | 15 s demo (800x471, 10 fps) |
| `screenshots/aside-{quiet,suggestion}-1280x800.png` | Store screenshots |
| `LISTING.md` | EN/JA listing, permission and privacy answers, handoff |
| `PRIVACY.md` | Privacy policy draft (EN/JA) |
