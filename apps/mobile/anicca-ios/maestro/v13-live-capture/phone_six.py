"""Ephemeral simulator-only verification. Run from apps/mobile/anicca-ios."""
import json
import os
from pathlib import Path
import plistlib
import shutil
import signal
import subprocess
import tempfile

BUNDLE = "ai.anicca.app.ios"
FLOW = Path(__file__).resolve().with_name("phone-six.yaml")
LOCALES = {
    "ja": ("ja_JP", "今の暮らしを続けたら", "眠ってばかりの目覚まし時計に、どんな名前をつける？"),
    "en": ("en_US", "If life continues like this", "What would you name an alarm clock that always sleeps in?"),
    "es": ("es_ES", "Si sigues así", "¿Cómo llamarías a un despertador que se queda dormido?"),
    "fr": ("fr_FR", "Si ce rythme continue", "Quel nom donnerais-tu à un réveil qui dort trop ?"),
    "de": ("de_DE", "Wenn es so weitergeht", "Wie würdest du einen Wecker nennen, der immer verschläft?"),
    "pt-BR": ("pt_BR", "Se esse ritmo continuar", "Que nome você daria a um despertador que dorme demais?"),
}
MANUAL = {
    "ja": "文字で入力・手動再生", "en": "Type and play manually",
    "es": "Texto y reproducción manual", "fr": "Saisie et lecture manuelles",
    "de": "Manuell tippen und abspielen", "pt-BR": "Digitar e reproduzir manualmente",
}
SHOTS = ("01-consent", "02-home", "03-locale", "04-keyboard", "05-reply", "06-call-ready", "07-manual")


def seed(container, lang, locale):
    # OnboardingState.Snapshot. No identity, prior turns, personality, consent
    # or model output. ConsentStore and the optional research switch start off.
    path = container / "Library/Preferences" / (BUNDLE + ".plist")
    path.parent.mkdir(parents=True, exist_ok=True)
    snapshot = dict(step=17, points=0, answers={}, texts={"name": "Demo"})
    data = {"anicca.onboarding.v1": json.dumps(snapshot).encode(),
            "AppleLanguages": [lang], "AppleLocale": locale, "ANICCA_LANG": lang}
    path.write_bytes(plistlib.dumps(data, fmt=plistlib.FMT_BINARY))


def sim(*args):
    return subprocess.check_output(["xcrun", "simctl", *args], text=True,
                                   stderr=subprocess.DEVNULL, timeout=180).strip()


def device_type():
    devices = json.loads(sim("list", "devices", "available", "-j"))["devices"]
    candidates = [(runtime, d) for runtime, ds in devices.items() if ".iOS-" in runtime
                  for d in ds if d["name"].startswith("iPhone ") and d.get("deviceTypeIdentifier")]
    runtime, device = max(candidates, key=lambda pair: (
        tuple(map(int, pair[0].split(".iOS-")[1].split("-"))),
        pair[1]["name"].endswith("Pro Max"), pair[1]["name"]))
    return device["deviceTypeIdentifier"], runtime


def capture(udid, lang, out):
    _, title, question = LOCALES[lang]
    video = out / "capture.mp4"
    with tempfile.TemporaryDirectory() as tmp, open(os.devnull, "wb") as sink:
        rec = subprocess.Popen(["xcrun", "simctl", "io", udid, "recordVideo",
                                "--codec", "h264", str(video)], stdout=sink, stderr=sink)
        try:
            result = subprocess.run(
                ["maestro", "--device", udid, "test", "-e", f"LOCALE={lang}",
                 "-e", f"FUTURE={title}", "-e", f"QUESTION={question}",
                 "-e", f"MANUAL={MANUAL[lang]}", str(FLOW), "--test-output-dir", "."], cwd=tmp, timeout=780,
                stdout=sink, stderr=sink)
        finally:
            if rec.poll() is None:
                rec.send_signal(signal.SIGINT)
                try:
                    rec.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    rec.kill()
                    rec.wait()
            for name in SHOTS:
                shot = next(Path(tmp).rglob(name + ".png"), None)
                if shot:
                    shutil.copyfile(shot, out / shot.name)
        return result.returncode


def run(lang, app, info, kind, runtime):
    out = Path("out", lang).resolve()
    out.mkdir(parents=True, exist_ok=True)
    report = dict(lang=lang, build=info["CFBundleVersion"], version=info["CFBundleShortVersionString"],
                  proof_sha=os.environ["GITHUB_SHA"], runtime=runtime, device=kind, passed=False)
    udid = None
    try:
        report["stage"] = "create"
        udid = sim("create", "Proof-" + lang, kind, runtime)
        report["stage"] = "boot"
        sim("bootstatus", udid, "-b")
        report["stage"] = "install"
        sim("install", udid, str(app))
        container = Path(sim("get_app_container", udid, BUNDLE, "data"))
        seed(container, lang, LOCALES[lang][0])
        report["stage"] = "maestro"
        report["exit"] = capture(udid, lang, out)
        if report["exit"] == 0:
            report["stage"] = "files"
            video = out / "capture.mp4"
            if video.stat().st_size > 1024 and all((out / (s + ".png")).stat().st_size for s in SHOTS):
                report.update(stage="complete", passed=True)
    except (OSError, ValueError, subprocess.SubprocessError) as problem:
        report["error"] = type(problem).__name__
    finally:
        if udid:
            for action in ("shutdown", "delete"):
                try:
                    sim(action, udid)
                except subprocess.SubprocessError:
                    report["cleanup_warning"] = True
        report["screens"] = [s for s in SHOTS if (out / (s + ".png")).is_file()]
        (out / "result.json").write_text(json.dumps(report, indent=2) + "\n")
        print(lang, report["stage"], report["screens"])
    return report["passed"]


def main():
    for app in Path("build/Build/Products").glob("*-iphonesimulator/*.app"):
        info = plistlib.loads((app / "Info.plist").read_bytes())
        if info.get("CFBundleIdentifier") == BUNDLE:
            break
    else:
        raise SystemExit("No simulator app")
    if str(info.get("RESET_ON_LAUNCH", "")).lower() in ("yes", "true", "1"):
        raise SystemExit("Build would clear the onboarding snapshot")
    kind, runtime = device_type()
    lang = os.environ["PROOF_LANGUAGE"]
    if lang not in LOCALES:
        raise SystemExit("unsupported locale")
    return 0 if run(lang, app.resolve(), info, kind, runtime) else 1


if __name__ == "__main__":
    raise SystemExit(main())
