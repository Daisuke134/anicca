#!/usr/bin/env python3
"""Record a 15-second demo GIF of Anicca Aside running in Chrome on a sample page.

Runs Chrome (headed) on a virtual X display, loads the unpacked extension, opens
the sample page and the extension's side panel page as two windows, and captures
the screen with ffmpeg. All state shown comes from the shipped code:
- the first interaction is a real click on the panel's Check now button.
- the 15-minute suggestion at the end is computed by importing the shipped
  intervention_policy.js and calling decideAsideAction({dwellSeconds: 915}).
It is labelled in the listing; it is not 15 minutes of wall clock.
"""
import base64, hashlib, json, os, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

try:
    import websocket  # websocket-client
except ImportError:
    sys.exit("pip install websocket-client")

HERE = Path(__file__).resolve().parent
EXT = HERE.parent.parent           # apps/anicca-aside
SAMPLE = HERE / "sample-page.html"
OUT_GIF = HERE / "anicca-aside-demo.gif"
OUT_MP4 = HERE / "anicca-aside-demo.mp4"
DISPLAY = ":99"
PORT = 9333
SCREEN = (1400, 860)
DURATION = 15.0


def extension_id(path: Path) -> str:
    h = hashlib.sha256(str(path).encode()).hexdigest()[:32]
    return "".join(chr(ord("a") + int(c, 16)) for c in h)


class CDP:
    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=20)
        self.n = 0

    def call(self, method, **params):
        self.n += 1
        mid = self.n
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


def http_json(url):
    with urllib.request.urlopen(url, timeout=2) as r:
        return json.load(r)


def wait_port(deadline=30):
    end = time.time() + deadline
    while time.time() < end:
        try:
            return http_json(f"http://127.0.0.1:{PORT}/json/version")
        except Exception:
            time.sleep(0.25)
    raise SystemExit("chrome devtools did not come up")


def new_window(ws_browser, url):
    t = ws_browser.call("Target.createTarget", url=url, newWindow=True)["targetId"]
    w = ws_browser.call("Browser.getWindowForTarget", targetId=t)["windowId"]
    return t, w


def bounds(ws_browser, window_id, left, top, width, height):
    ws_browser.call("Browser.setWindowBounds", windowId=window_id,
                    bounds={"left": left, "top": top, "width": width, "height": height,
                            "windowState": "normal"})


def page_socket(target_id):
    for _ in range(40):
        for t in http_json(f"http://127.0.0.1:{PORT}/json/list"):
            if t["id"] == target_id and t.get("webSocketDebuggerUrl"):
                return t["webSocketDebuggerUrl"]
        time.sleep(0.25)
    raise SystemExit("no page socket")


def main():
    procs = []
    env = dict(os.environ, DISPLAY=DISPLAY)
    profile = Path("/tmp/anicca-aside-profile")
    shutil.rmtree(profile, ignore_errors=True)
    procs.append(subprocess.Popen(["Xvfb", DISPLAY, "-screen", "0",
                                   f"{SCREEN[0]}x{SCREEN[1]}x24", "-nolisten", "tcp"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    time.sleep(1.0)
    chrome = subprocess.Popen([
        "google-chrome", "--no-first-run", "--no-default-browser-check", "--disable-gpu",
        "--disable-dev-shm-usage", "--disable-features=Translate",
        "--enable-unsafe-extension-debugging",
        f"--user-data-dir={profile}", f"--remote-debugging-port={PORT}",
        "--window-size=880,720", "about:blank",
    ], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    procs.append(chrome)
    try:
        info = wait_port()
        ws_browser = CDP(info["webSocketDebuggerUrl"])

        # Chrome 137+ ignores --load-extension; load unpacked over CDP instead.
        ext = ws_browser.call("Extensions.loadUnpacked", path=str(EXT))["id"]

        sample_t, sample_w = new_window(ws_browser, f"file://{SAMPLE}")
        panel_t, panel_w = new_window(ws_browser, f"chrome-extension://{ext}/sidepanel.html")
        bounds(ws_browser, sample_w, 8, 24, 884, 800)
        bounds(ws_browser, panel_w, 900, 24, 492, 800)
        time.sleep(1.6)

        sample = CDP(page_socket(sample_t))
        panel = CDP(page_socket(panel_t))
        panel.call("Runtime.enable")

        # start recording the virtual screen
        rec = subprocess.Popen([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "x11grab", "-framerate", "10",
            "-video_size", f"{SCREEN[0]}x{SCREEN[1]}", "-i", DISPLAY,
            "-t", str(DURATION), "-pix_fmt", "yuv420p", str(OUT_MP4),
        ], env=env)

        def js(sock, expr, await_promise=False):
            r = sock.call("Runtime.evaluate", expression=expr, awaitPromise=await_promise,
                          returnByValue=True)
            return r.get("result", {}).get("value")

        time.sleep(2.4)  # opening shot: sample page + quiet panel
        js(panel, "document.getElementById('check-btn').click()")  # real click, no friction
        time.sleep(2.4)
        js(sample, "window.scrollBy({top: 220, behavior: 'smooth'})")
        time.sleep(1.6)
        # 15-minute state, computed by the shipped policy module
        js(panel, """(async () => {
            const m = await import('./intervention_policy.js');
            const d = m.decideAsideAction({dwellSeconds: 915, tabSwitchesPerMin: 0, locale: navigator.language});
            document.getElementById('status-card').textContent = d.content;
            return d.tool;
        })()""", await_promise=True)
        time.sleep(3.0)
        js(sample, "window.scrollBy({top: 260, behavior: 'smooth'})")
        rec.wait(timeout=30)

        # GIF: 10 fps, 1280x800 -> 800x500, 128-colour palette
        subprocess.run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(OUT_MP4),
            "-vf", "fps=10,crop=1400:824:0:0,scale=800:-1:flags=lanczos,split[s0][s1];"
                   "[s0]palettegen=max_colors=160:stats_mode=diff[p];"
                   "[s1][p]paletteuse=dither=bayer:bayer_scale=3",
            "-loop", "0", str(OUT_GIF),
        ], check=True)
        print("ext_id", ext)
        print("mp4", OUT_MP4, os.path.getsize(OUT_MP4))
        print("gif", OUT_GIF, os.path.getsize(OUT_GIF))
    finally:
        for p in reversed(procs):
            p.terminate()
            try:
                p.wait(timeout=5)
            except Exception:
                p.kill()


if __name__ == "__main__":
    main()
