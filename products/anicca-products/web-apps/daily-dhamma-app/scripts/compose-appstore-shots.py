#!/usr/bin/env python3
"""Composite real iOS Simulator captures into 1290x2796 App Store screenshots.

Matches the live Daily Dhamma App Store 6.9"/6.7" framing (1290x2796 RGB PNG,
white background, headline + subheadline at top, crisp rounded phone bezel).
Rejects flat/synthetic placeholder inputs.
"""
import argparse
import os
import sys
import tempfile
from PIL import Image, ImageDraw, ImageFont, ImageStat

CANVAS_W = 1290
CANVAS_H = 2796
BEZEL_BOX = (143, 537, 1158, 2689)
BEZEL_THICKNESS = 14
BEZEL_RADIUS = 132
SCREEN_RADIUS = 118

FONT_CANDIDATES_BOLD = [
    "/System/Library/Fonts/SFNS.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
FONT_CANDIDATES_REG = [
    "/System/Library/Fonts/SFNS.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]


def load_font(candidates, size):
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default()


def validate_raw_capture(im, label):
    w, h = im.size
    if w < 600 or h < 1200 or h <= w:
        raise ValueError(f"{label}: expected portrait iPhone capture (>=600x1200), got {w}x{h}")
    stat = ImageStat.Stat(im.convert("RGB"))
    max_std = max(stat.stddev)
    if max_std < 3.0:
        raise ValueError(f"{label}: capture looks flat/blank (max channel stddev={max_std:.2f})")


def draw_centered_lines(draw, lines, y_start, font, fill, line_spacing):
    y = y_start
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        draw.text(((CANVAS_W - tw) // 2, y), line, font=font, fill=fill)
        y += th + line_spacing
    return y


def compose_shot(raw_path, out_path, headline_lines, subheadline):
    raw = Image.open(raw_path).convert("RGB")
    validate_raw_capture(raw, raw_path)

    canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    h_font = load_font(FONT_CANDIDATES_BOLD, 92 if len(headline_lines) == 2 else 88)
    s_font = load_font(FONT_CANDIDATES_REG, 54)

    y_top = 112 if len(headline_lines) == 2 else 150
    y_after = draw_centered_lines(draw, headline_lines, y_top, h_font, (12, 12, 12), 18)
    draw_centered_lines(draw, [subheadline], y_after + 26, s_font, (28, 28, 28), 10)

    x0, y0, x1, y1 = BEZEL_BOX
    # Soft subtle border + black bezel
    draw.rounded_rectangle([x0, y0, x1, y1], radius=BEZEL_RADIUS, fill=(14, 14, 14))

    sx0 = x0 + BEZEL_THICKNESS
    sy0 = y0 + BEZEL_THICKNESS
    sx1 = x1 - BEZEL_THICKNESS
    sy1 = y1 - BEZEL_THICKNESS
    sw, sh = sx1 - sx0, sy1 - sy0

    # Center-crop/fit raw capture to inner screen ratio without distortion
    raw_ratio = raw.width / raw.height
    dst_ratio = sw / sh
    if raw_ratio > dst_ratio:
        new_w = int(round(raw.height * dst_ratio))
        left = (raw.width - new_w) // 2
        cropped = raw.crop((left, 0, left + new_w, raw.height))
    else:
        new_h = int(round(raw.width / dst_ratio))
        top = (raw.height - new_h) // 2
        cropped = raw.crop((0, top, raw.width, top + new_h))

    resized = cropped.resize((sw, sh), Image.Resampling.LANCZOS)
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw - 1, sh - 1], radius=SCREEN_RADIUS, fill=255)
    canvas.paste(resized, (sx0, sy0), mask)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    canvas.save(out_path, format="PNG", optimize=True)

    # Readback verification
    check = Image.open(out_path)
    if check.size != (CANVAS_W, CANVAS_H) or check.mode != "RGB":
        raise RuntimeError(f"Output verification failed: {check.size} {check.mode}")
    return out_path


def self_test():
    with tempfile.TemporaryDirectory() as td:
        # 1. Valid synthetic portrait test image must produce 1290x2796 RGB PNG
        good = Image.new("RGB", (1290, 2796), (245, 240, 232))
        d = ImageDraw.Draw(good)
        d.rectangle([200, 900, 1090, 1500], fill=(30, 30, 30))
        raw_ok = os.path.join(td, "ok.png")
        out_ok = os.path.join(td, "out.png")
        good.save(raw_ok)
        compose_shot(raw_ok, out_ok, ["Buddhist wisdom,", "every day"], "Authentic Dhammapada verses")
        im = Image.open(out_ok)
        assert im.size == (CANVAS_W, CANVAS_H) and im.mode == "RGB"

        # 2. Blank image must be rejected
        blank = Image.new("RGB", (1290, 2796), (255, 255, 255))
        raw_blank = os.path.join(td, "blank.png")
        blank.save(raw_blank)
        try:
            compose_shot(raw_blank, os.path.join(td, "bad.png"), ["Test"], "Test")
            raise AssertionError("Expected blank image to fail validation")
        except ValueError:
            pass

        # 3. Landscape image must be rejected
        land = Image.new("RGB", (1200, 600), (20, 20, 20))
        ImageDraw.Draw(land).rectangle([10, 10, 500, 500], fill=(240, 240, 240))
        raw_land = os.path.join(td, "land.png")
        land.save(raw_land)
        try:
            compose_shot(raw_land, os.path.join(td, "bad2.png"), ["Test"], "Test")
            raise AssertionError("Expected landscape image to fail validation")
        except ValueError:
            pass

    print("SELF_TEST PASS (valid=1290x2796 RGB, blank=rejected, landscape=rejected)")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--light-raw")
    p.add_argument("--dark-raw")
    p.add_argument("--out-dir")
    args = p.parse_args()

    if args.self_test:
        self_test()
        return

    if not (args.light_raw and args.dark_raw and args.out_dir):
        p.error("Provide --self-test or all of --light-raw, --dark-raw, --out-dir")

    out1 = compose_shot(
        args.light_raw,
        os.path.join(args.out_dir, "01-en-light-1290x2796.png"),
        ["Buddhist wisdom,", "every day"],
        "Authentic Dhammapada verses",
    )
    out3 = compose_shot(
        args.dark_raw,
        os.path.join(args.out_dir, "03-en-dark-1290x2796.png"),
        ["Beautiful in any light"],
        "Easy on the eyes, day or night",
    )
    print(f"COMPOSED {out1} and {out3}")


if __name__ == "__main__":
    main()
