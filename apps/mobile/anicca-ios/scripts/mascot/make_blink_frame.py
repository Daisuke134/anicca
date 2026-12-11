#!/usr/bin/env python3
"""Build the mascot's blink frame (`v13-blink`) from the shipped expressions.

The idle state blinks every few seconds (César Álvarez, "How to Create an
Animated Mascot for Your App", 2026-10-08: "a gentle breathing motion, a slow
blink every few seconds"). The flat PNG faces have no separate eye layer, so
the blink frame is the `v13-happy` face with only its two eye regions taken
from `v13-sleepy` (closed eyes). Body, sprout and mouth stay byte-identical to
`v13-happy`, so swapping the two images for ~0.12 s reads as a blink.

Standard library only (PNG decode/encode for 8-bit RGBA, non-interlaced).
Deterministic: re-running writes the same bytes.

From `apps/mobile/anicca-ios`:

    python3 scripts/mascot/make_blink_frame.py
"""
from pathlib import Path
import struct
import zlib

ASSETS = Path(__file__).resolve().parents[2] / "aniccaios/V13/Assets.xcassets"
HAPPY = ASSETS / "v13-happy.imageset/v13-happy.png"
SLEEPY = ASSETS / "v13-sleepy.imageset/v13-sleepy.png"
OUT_DIR = ASSETS / "v13-blink.imageset"
OUT = OUT_DIR / "v13-blink.png"

# Eye boxes (x0, y0, x1, y1), exclusive ends, in the 1200x1200 artwork.
# Measured from dark-pixel components: happy eyes are x 423-527 / 673-777,
# y 523-582; sleepy closed eyes are x 415-534 / 665-784, y 520-579; the happy
# mouth starts at y 591. The boxes cover both faces' eyes with a small margin
# and stop above the mouth.
EYE_BOXES = [(408, 512, 542, 588), (658, 512, 792, 588)]


def read_png(path):
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    pos, idat, header = 8, b"", None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            idat += body
        pos += 12 + length
    width, height, depth, color, _, _, interlace = header
    assert (depth, color, interlace) == (8, 6, 0), f"{path}: need 8-bit RGBA, non-interlaced"
    raw = zlib.decompress(idat)
    stride, bpp = width * 4, 4
    rows, prev, i = [], bytearray(stride), 0
    for _ in range(height):
        kind, line = raw[i], bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if kind == 1:
                line[x] = (line[x] + a) & 255
            elif kind == 2:
                line[x] = (line[x] + b) & 255
            elif kind == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif kind == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[x] = (line[x] + pred) & 255
        rows.append(line)
        prev = line
    return width, height, rows


def write_png(path, width, height, rows):
    raw = b"".join(b"\x00" + bytes(row) for row in rows)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    path.write_bytes(png)


def main():
    w, h, happy = read_png(HAPPY)
    w2, h2, sleepy = read_png(SLEEPY)
    assert (w, h) == (w2, h2) == (1200, 1200)
    for x0, y0, x1, y1 in EYE_BOXES:
        for y in range(y0, y1):
            happy[y][x0 * 4:x1 * 4] = sleepy[y][x0 * 4:x1 * 4]
    OUT_DIR.mkdir(exist_ok=True)
    write_png(OUT, w, h, happy)
    (OUT_DIR / "Contents.json").write_text(
        '{"images":[{"filename":"v13-blink.png","idiom":"universal"}],"info":{"author":"xcode","version":1}}'
    )
    print(f"wrote {OUT.relative_to(ASSETS.parents[1])}")


if __name__ == "__main__":
    main()
