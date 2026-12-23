"""Run once, on an already consented, fresh demo guest in a booted iPhone simulator."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import plistlib
import subprocess
import xml.etree.ElementTree as ET

from PIL import Image

FLOW = Path(__file__).resolve().parents[1] / "maestro/manual/quick-sequence.yaml"
BUNDLE = "ai.anicca.app.ios"
LABELS = {"ja": ("あとでやる", "ちょっとつらい"), "en": ("Later", "Feeling low")}


def verify(out, *, silence=False):
    root = ET.parse(out / "junit.xml").getroot()
    if root.tag not in {"testsuite", "testsuites"} or len(list(root.iter("testcase"))) != 1:
        raise ValueError("Expected exactly one test case")
    for node in root.iter():
        if node.tag in {"testsuite", "testsuites"}:
            if node.get("tests", "1") != "1" or len(list(node.iter("testcase"))) != 1:
                raise ValueError("Inconsistent test count")
        if (node.tag in {"error", "failure", "skipped", "disabled"} or
                node.get("status", "").strip().lower() not in {"", "run", "passed", "success", "completed"} or
                node.get("result", "").strip().lower() not in {"", "passed", "success", "completed"} or
                any(node.get(k, "0") != "0" for k in ("errors", "failures", "skipped", "disabled"))):
            raise ValueError("Incomplete Maestro run")
    case = next(root.iter("testcase"))
    flow = FLOW.with_name("silence-resume.yaml") if silence else FLOW
    # Both pinned flows use an unquoted, top-level name in the first YAML document.
    header = flow.read_text().split("\n---\n", 1)[0]
    titles = [line[6:] for line in header.splitlines() if line.startswith("name: ")]
    if (case.get("status") != "SUCCESS" or Path(case.get("file", "")).name != flow.name
            or titles != [case.get("name")]):
        raise ValueError("Expected a successful run of the selected Maestro flow")
    hashes = {}
    seen = set()
    size = None
    names = ("explicit-pass", "resumed-reply") if silence else ("turn-1", "turn-2", "turn-3")
    for name in names:
        shots = list(out.rglob(f"{name}.png"))
        if len(shots) != 1:
            raise ValueError(f"Expected one screenshot of {name}")
        data = shots[0].read_bytes()
        try:
            with Image.open(BytesIO(data), formats=["PNG"]) as image:
                image.verify()
            with Image.open(BytesIO(data), formats=["PNG"]) as image:
                if (image.width < 320 or image.height <= image.width or image.is_animated
                        or (size and image.size != size)):
                    raise ValueError("Expected matching portrait screenshots")
                size = image.size
                pixels = hashlib.sha256(image.convert("RGB").tobytes()).digest()
        except (SyntaxError, OSError) as error:
            raise ValueError("Unreadable screenshot") from error
        if pixels in seen:
            raise ValueError("Repeated screenshot")
        seen.add(pixels)
        hashes[shots[0].name] = hashlib.sha256(data).hexdigest()
    return hashes


def eligible(runtimes, udid):
    return any(d.get("udid") == udid and d.get("state") == "Booted"
               and ".iPhone-" in d.get("deviceTypeIdentifier", "")
               for runtime, devices in runtimes.items() if ".iOS-" in runtime for d in devices)


def simulator_info(udid):
    def sim(*args):
        return subprocess.check_output(["xcrun", "simctl", *args], timeout=30, text=True).strip()

    runtimes = json.loads(sim("list", "devices", "available", "-j"))["devices"]
    if not eligible(runtimes, udid):
        raise ValueError("Specify the exact UDID of a booted iPhone simulator")
    app = Path(sim("get_app_container", udid, BUNDLE, "app"))
    info = plistlib.loads((app / "Info.plist").read_bytes())
    if info["CFBundleIdentifier"] != BUNDLE:
        raise ValueError("Unexpected app")
    return {"version": info["CFBundleShortVersionString"], "build": info["CFBundleVersion"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--lang", choices=LABELS, required=True)
    parser.add_argument("--udid", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--send-live", required=True, action="store_true",
                        help="Send a real quick reply sequence on a fresh simulator guest")
    parser.add_argument("--silence-resume", action="store_true")
    args = parser.parse_args()
    if args.silence_resume and args.lang != "en":
        parser.error("--silence-resume requires en")
    info = simulator_info(args.udid)
    out = args.out.resolve()
    out.mkdir(mode=0o700, exist_ok=False)
    later, low = LABELS[args.lang]
    if args.silence_resume:
        flow = FLOW.with_name("silence-resume.yaml")
        flags = ["-e", "CONFIRM_SILENCE_RESUME=yes"]
    else:
        flow = FLOW
        flags = ["-e", "CONFIRM_THREE_TURNS=yes", "-e", f"LATER={later}", "-e", f"LOW={low}"]
    cmd = ["maestro", "--device", args.udid, "test", *flags, str(flow),
           "--format", "junit", "--output", "junit.xml", "--test-output-dir", "."]
    with (out / "maestro.log").open("wb") as log:
        subprocess.run(cmd, cwd=out, check=True, timeout=600, stdout=log, stderr=subprocess.STDOUT)
    record = dict(info, language=args.lang, simulator=True, screenshots=verify(out, silence=args.silence_resume),
                  flow_sha256=hashlib.sha256(flow.read_bytes()).hexdigest())
    (out / "verified.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    main()
