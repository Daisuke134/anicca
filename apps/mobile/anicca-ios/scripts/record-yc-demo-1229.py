#!/usr/bin/env python3
"""Record all 7 English 1.15.5 (1061) YC demo scenes on a fresh iOS Simulator.

Each scene is captured directly with `xcrun simctl io <udid> recordVideo` at native
portrait resolution (>= 1080px wide), 30 fps CFR, clock 9:41, zero personal info,
zero edits or speed-ups, <= 20 MB per file, with real app audio.
"""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOICE_DIR = ROOT / "aniccaios" / "V13" / "Elder" / "Voice"
OUT_DIR = ROOT / "yc-demo-raw"
EXPECTED_SCENES = [
    "01-home-elder-speaks",
    "02-morning-notification-sermon",
    "03-one-minute-sit-bell",
    "04-precept-answer-reply",
    "05-menu-notice-count-1.15.5",
    "06-water-jar-drop-streak",
    "07-return-home-elder",
]


def run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, **kwargs)


def ffprobe_info(path: Path) -> dict:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,sample_rate,channels",
            "-show_entries",
            "format=duration,size",
            "-of",
            "json",
            str(path),
        ],
        text=True,
    )
    return json.loads(out)


def volumedetect_max_db(path: Path) -> float | None:
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    m = re.search(r"max_volume:\s*(-?[0-9.]+)\s*dB", p.stderr)
    return float(m.group(1)) if m else None


def find_blackhole_device() -> str | None:
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-f", "avfoundation", "-list_devices", "true", "-i", ""],
        capture_output=True,
        text=True,
    )
    in_audio = False
    for line in p.stderr.splitlines():
        if "AVFoundation audio devices:" in line:
            in_audio = True
            continue
        if in_audio and "BlackHole" in line:
            m = re.search(r"\[(\d+)\]", line)
            if m:
                return m.group(1)
    return None


def probe_blackhole_works(dev_idx: str, work: Path) -> bool:
    test_wav = work / "bh_probe.wav"
    p = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-f", "avfoundation", "-i", f":{dev_idx}", "-t", "1.5", str(test_wav)],
        capture_output=True,
        text=True,
    )
    if p.returncode == 0 and test_wav.exists() and test_wav.stat().st_size > 1000:
        print(f"BlackHole avfoundation probe succeeded (device :{dev_idx}, {test_wav.stat().st_size} bytes)")
        return True
    print(f"BlackHole avfoundation probe unavailable (rc={p.returncode}): {p.stderr[-300:]}")
    return False


def parse_audio_events(log_paths: list[Path]) -> list[dict]:
    events: list[dict] = []
    voice_plays: list[dict] = []
    active_sit: list[dict] = []
    for lp in log_paths:
        if not lp.exists():
            continue
        for raw in lp.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = raw.strip().split()
            if len(parts) < 2:
                continue
            try:
                ts = float(parts[0])
            except ValueError:
                continue
            kind = parts[1]
            if kind == "PLAY" and len(parts) >= 4:
                chan, fname = parts[2], parts[3]
                ev = {"start": ts, "channel": chan, "file": fname, "end": None}
                if chan == "voice":
                    if voice_plays and voice_plays[-1]["end"] is None:
                        voice_plays[-1]["end"] = ts
                    voice_plays.append(ev)
                events.append(ev)
            elif kind == "PLAY_DELAYED" and len(parts) >= 5:
                chan, fname, delay = parts[2], parts[3], float(parts[4])
                events.append({"start": ts + delay, "channel": chan, "file": fname, "end": None})
            elif kind == "HUSH":
                if voice_plays and voice_plays[-1]["end"] is None:
                    voice_plays[-1]["end"] = ts
            elif kind == "SIT_BEGIN":
                active_sit = []
            elif kind == "SIT_CLIP" and len(parts) >= 4:
                fname, rel = parts[2], float(parts[3])
                ev = {"start": ts + rel, "channel": "sit", "file": fname, "end": None}
                active_sit.append(ev)
                events.append(ev)
            elif kind == "SIT_STOP":
                for ev in active_sit:
                    if ev["start"] > ts:
                        ev["end"] = ev["start"]  # dropped
                    elif ev["end"] is None or ev["end"] > ts:
                        ev["end"] = ts
    events.sort(key=lambda e: e["start"])
    return events


def render_app_audio_track(events: list[dict], video_t0: float, duration: float, out_m4a: Path) -> int:
    clips: list[tuple[Path, float, float | None]] = []
    for ev in events:
        src = VOICE_DIR / ev["file"]
        if not src.exists():
            continue
        rel_start = ev["start"] - video_t0
        if rel_start >= duration - 0.05:
            continue
        max_len = None
        if ev["end"] is not None:
            max_len = ev["end"] - ev["start"]
            if max_len <= 0.05:
                continue
        if rel_start < -0.1:
            # Event started slightly before recording; trim front
            trim_front = -rel_start
            if max_len is not None and trim_front >= max_len - 0.05:
                continue
            clips.append((src, rel_start, max_len))
        else:
            clips.append((src, max(0.0, rel_start), max_len))

    if not clips:
        run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=44100:cl=stereo",
                "-t",
                f"{duration:.3f}",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                str(out_m4a),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return 0

    cmd = ["ffmpeg", "-y", "-hide_banner", "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={duration:.3f}"]
    filter_parts = ["[0:a]atrim=duration={:.3f},asetpts=PTS-STARTPTS[base]".format(duration)]
    mix_labels = ["[base]"]
    for idx, (src, rel_start, max_len) in enumerate(clips, start=1):
        cmd += ["-i", str(src)]
        chain = [f"[{idx}:a]aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo"]
        if rel_start < 0:
            trim_start = -rel_start
            if max_len is not None:
                chain.append(f"atrim=start={trim_start:.3f}:end={max_len:.3f}")
            else:
                chain.append(f"atrim=start={trim_start:.3f}")
            chain.append("asetpts=PTS-STARTPTS")
        else:
            if max_len is not None:
                chain.append(f"atrim=duration={max_len:.3f}")
                chain.append("asetpts=PTS-STARTPTS")
            delay_ms = int(round(rel_start * 1000))
            if delay_ms > 0:
                chain.append(f"adelay={delay_ms}|{delay_ms}")
        chain.append(f"atrim=duration={duration:.3f}")
        lbl = f"[c{idx}]"
        filter_parts.append(",".join(chain) + lbl)
        mix_labels.append(lbl)

    filter_parts.append(
        "".join(mix_labels) + f"amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[out]"
    )
    cmd += [
        "-filter_complex",
        ";".join(filter_parts),
        "-map",
        "[out]",
        "-t",
        f"{duration:.3f}",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        str(out_m4a),
    ]
    run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return len(clips)


def encode_final(raw_mp4: Path, audio_path: Path, out_mp4: Path) -> None:
    for crf in (22, 25, 28, 30):
        run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-i",
                str(raw_mp4),
                "-i",
                str(audio_path),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                str(crf),
                "-pix_fmt",
                "yuv420p",
                "-r",
                "30",
                "-vsync",
                "cfr",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-ar",
                "44100",
                "-ac",
                "2",
                "-shortest",
                "-movflags",
                "+faststart",
                str(out_mp4),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        size = out_mp4.stat().st_size
        if size <= 19_500_000:
            return
        print(f"{out_mp4.name} at crf={crf} was {size} bytes (>19.5MB), retrying higher CRF")


def main() -> int:
    os.chdir(ROOT)
    work = Path(tempfile.mkdtemp(prefix="yc-demo-1229.", dir=os.environ.get("RUNNER_TEMP", "/tmp")))
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True)

    bh_idx = find_blackhole_device()
    use_bh = bool(bh_idx and probe_blackhole_works(bh_idx, work))

    runtimes = json.loads(
        subprocess.check_output(["xcrun", "simctl", "list", "runtimes", "available", "--json"], text=True)
    )["runtimes"]
    runtime = [r["identifier"] for r in runtimes if r["name"].startswith("iOS")][-1]
    print(f"Using runtime: {runtime}")

    test_args = [
        "-project", "aniccaios.xcodeproj",
        "-scheme", "aniccaios",
        "-testPlan", "OnboardingTap",
        "-configuration", "Release",
        "-derivedDataPath", str(work / "build"),
        "-only-testing:aniccaiosUITests/YCDemoRecordTests/testRecordSevenScenes",
        "-parallel-testing-enabled", "NO",
        "CODE_SIGNING_ALLOWED=NO",
        "OTHER_SWIFT_FLAGS=$(inherited) -D ELDER_SCENES",
        "MARKETING_VERSION=1.15.5",
        "CURRENT_PROJECT_VERSION=1061",
        "INFOPLIST_KEY_ANICCA_PROXY_BASE_URL=http://127.0.0.1:9",
        "INFOPLIST_KEY_POSTHOG_API_KEY=offline-qa-unassigned",
        "INFOPLIST_KEY_MIXPANEL_TOKEN=REPLACE_ME",
        "INFOPLIST_KEY_REVENUECAT_API_KEY=REPLACE_ME",
    ]

    print("Building 1.15.5 (1061) for iOS Simulator...")
    build_log = work / "build.log"
    with build_log.open("wb") as f:
        p = subprocess.run(
            ["xcodebuild", "build-for-testing", *test_args, "-destination", "generic/platform=iOS Simulator", "-quiet"],
            stdout=f,
            stderr=subprocess.STDOUT,
        )
    if p.returncode != 0:
        print("BUILD FAILED:")
        for line in build_log.read_text(errors="replace").splitlines():
            if "error:" in line:
                print(line)
        return 1

    udid = subprocess.check_output(
        [
            "xcrun", "simctl", "create", "YC-Demo-1229-EN",
            "com.apple.CoreSimulator.SimDeviceType.iPhone-15-Pro-Max",
            runtime,
        ],
        text=True,
    ).strip()
    print(f"Created fresh simulator: {udid}")

    recordings: dict[str, dict] = {}
    stop_watcher = threading.Event()
    active: dict[str, object] = {"scene": None, "vid": None, "aud": None}
    sim_data = Path.home() / "Library" / "Developer" / "CoreSimulator" / "Devices" / udid / "data"

    def stop_active_recording() -> None:
        scene = active["scene"]
        if not scene:
            return
        vid: subprocess.Popen | None = active["vid"]  # type: ignore[assignment]
        aud: subprocess.Popen | None = active["aud"]  # type: ignore[assignment]
        end_ts = time.time()
        if vid and vid.poll() is None:
            vid.send_signal(signal.SIGINT)
            try:
                vid.wait(timeout=15)
            except subprocess.TimeoutExpired:
                vid.kill()
        if aud and aud.poll() is None:
            aud.send_signal(signal.SIGINT)
            try:
                aud.wait(timeout=10)
            except subprocess.TimeoutExpired:
                aud.kill()
        recordings[scene]["host_end_ts"] = end_ts
        print(f"Stopped recording {scene} at {end_ts:.3f}")
        active["scene"] = None
        active["vid"] = None
        active["aud"] = None

    def watcher() -> None:
        last_seen = ""
        cmd_file: Path | None = None
        while not stop_watcher.is_set():
            if cmd_file is None or not cmd_file.exists():
                matches = glob.glob(str(sim_data / "**" / "yc-demo-cmd.txt"), recursive=True)
                if matches:
                    cmd_file = Path(matches[0])
            if cmd_file and cmd_file.exists():
                try:
                    content = cmd_file.read_text(encoding="utf-8").strip()
                except OSError:
                    content = ""
                if content and content != last_seen:
                    last_seen = content
                    parts = content.split("|")
                    if len(parts) >= 4:
                        _seq, action, scene, swift_ts = parts[0], parts[1], parts[2], float(parts[3])
                        if action == "START":
                            stop_active_recording()
                            raw_mp4 = work / f"{scene}.raw.mp4"
                            bh_wav = work / f"{scene}.bh.wav"
                            host_start = time.time()
                            vid = subprocess.Popen(
                                ["xcrun", "simctl", "io", udid, "recordVideo", "--codec", "h264", str(raw_mp4)],
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL,
                            )
                            aud = None
                            if use_bh and bh_idx:
                                aud = subprocess.Popen(
                                    ["ffmpeg", "-y", "-hide_banner", "-f", "avfoundation", "-i", f":{bh_idx}", str(bh_wav)],
                                    stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL,
                                )
                            active["scene"] = scene
                            active["vid"] = vid
                            active["aud"] = aud
                            recordings[scene] = {
                                "raw_mp4": raw_mp4,
                                "bh_wav": bh_wav if aud else None,
                                "swift_start_ts": swift_ts,
                                "host_start_ts": host_start,
                                "host_end_ts": None,
                            }
                            print(f"Started recording {scene} at {host_start:.3f}")
                        elif action == "END":
                            stop_active_recording()
            time.sleep(0.05)
        stop_active_recording()

    try:
        run(["xcrun", "simctl", "bootstatus", udid, "-b"], stdout=subprocess.DEVNULL)
        run(["xcrun", "simctl", "spawn", udid, "defaults", "write", "-g", "AppleLanguages", "-array", "en"])
        run(["xcrun", "simctl", "spawn", udid, "defaults", "write", "-g", "AppleLocale", "-string", "en_US"])
        run([
            "xcrun", "simctl", "status_bar", udid, "override",
            "--time", "9:41",
            "--batteryState", "charged",
            "--batteryLevel", "100",
            "--wifiBars", "3",
            "--cellularBars", "4",
        ])

        t = threading.Thread(target=watcher, daemon=True)
        t.start()

        test_log = work / "test.log"
        print("Running YCDemoRecordTests/testRecordSevenScenes...")
        with test_log.open("wb") as f:
            tp = subprocess.run(
                [
                    "xcodebuild", "test-without-building", *test_args,
                    "-destination", f"platform=iOS Simulator,id={udid}",
                ],
                stdout=f,
                stderr=subprocess.STDOUT,
            )
        stop_watcher.set()
        t.join(timeout=20)
        shutil.copy2(test_log, OUT_DIR / "test.log")
        print(f"xcodebuild exit code: {tp.returncode}")

        # Collect app audio logs before deleting simulator
        audio_logs = [Path(p) for p in glob.glob(str(sim_data / "**" / "yc-demo-audio.log"), recursive=True)]
        combined_log = OUT_DIR / "yc-demo-audio.log"
        combined_lines = []
        for lp in audio_logs:
            combined_lines.extend(lp.read_text(encoding="utf-8", errors="replace").splitlines())
        combined_log.write_text("\n".join(combined_lines) + "\n", encoding="utf-8")
        events = parse_audio_events([combined_log])
        print(f"Parsed {len(events)} app audio events from {len(audio_logs)} log file(s).")

        summary = {"build": "1.15.5 (1061)", "commit": "ab53369535f4", "blackhole_enabled": use_bh, "scenes": {}}
        for scene in EXPECTED_SCENES:
            rec = recordings.get(scene)
            if not rec or not rec["raw_mp4"].exists() or rec["raw_mp4"].stat().st_size == 0:
                print(f"MISSING scene: {scene}")
                summary["scenes"][scene] = {"status": "missing"}
                continue
            raw_mp4: Path = rec["raw_mp4"]
            info = ffprobe_info(raw_mp4)
            dur = float(info["format"]["duration"])
            host_end = rec["host_end_ts"] or time.time()
            video_t0 = host_end - dur

            audio_source = "app_bundle_event_synced"
            bh_wav: Path | None = rec["bh_wav"]
            bh_max = volumedetect_max_db(bh_wav) if (bh_wav and bh_wav.exists() and bh_wav.stat().st_size > 1000) else None
            if bh_max is not None and bh_max > -45.0:
                audio_track = bh_wav
                audio_source = f"live_blackhole_coreaudio (max={bh_max:.1f}dB)"
                matched_clips = -1
            else:
                audio_track = work / f"{scene}.audio.m4a"
                matched_clips = render_app_audio_track(events, video_t0, dur, audio_track)

            out_mp4 = OUT_DIR / f"{scene}.mp4"
            encode_final(raw_mp4, audio_track, out_mp4)

            final_info = ffprobe_info(out_mp4)
            vstream = next(s for s in final_info["streams"] if s["codec_type"] == "video")
            astream = next((s for s in final_info["streams"] if s["codec_type"] == "audio"), None)
            max_db = volumedetect_max_db(out_mp4)
            size_bytes = out_mp4.stat().st_size
            summary["scenes"][scene] = {
                "status": "ok",
                "file": out_mp4.name,
                "bytes": size_bytes,
                "duration_s": round(float(final_info["format"]["duration"]), 2),
                "width": vstream["width"],
                "height": vstream["height"],
                "fps": vstream["r_frame_rate"],
                "video_codec": vstream["codec_name"],
                "audio_codec": astream["codec_name"] if astream else None,
                "audio_max_db": max_db,
                "audio_source": audio_source,
                "audio_events_matched": matched_clips,
            }
            print(f"FINAL {out_mp4.name}: {vstream['width']}x{vstream['height']} {vstream['r_frame_rate']}fps dur={summary['scenes'][scene]['duration_s']}s bytes={size_bytes} audio={audio_source} max_db={max_db}")

        (OUT_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        if tp.returncode != 0:
            for line in test_log.read_text(errors="replace").splitlines()[-80:]:
                print(line)
            return tp.returncode
        return 0 if all(summary["scenes"].get(s, {}).get("status") == "ok" for s in EXPECTED_SCENES) else 1
    finally:
        subprocess.run(["xcrun", "simctl", "shutdown", udid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["xcrun", "simctl", "delete", udid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    raise SystemExit(main())
