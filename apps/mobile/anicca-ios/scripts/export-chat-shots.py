"""Copy only the exact mode-specific App Store originals from a passed XCTest's exported attachments."""
import json
import re
import shutil
import struct
import sys
from pathlib import Path


def export(folder, out, mode="reply"):
    if mode not in {"reply", "no-send"}:
        raise ValueError("Unsupported listing mode")
    manifest = json.loads((folder / "manifest.json").read_text())
    images = {}
    names = (("15-chat-landing", "16b-chat-reply") if mode == "reply" else
             ("15-chat-landing", "17-reflection", "17b-practice-detail", "18-menu", "19-share"))
    for name in names:
        # xcresulttool naming used by fastlane snapshot's result-bundle collector.
        matches = [item["exportedFileName"] for test in manifest for item in test["attachments"]
                   if re.fullmatch(name + r"_\d+_[\da-fA-F-]{36}\.png",
                                   item.get("suggestedHumanReadableName") or "")]
        if len(matches) != 1 or Path(matches[0]).name != matches[0]:
            raise ValueError(f"Expected one local attachment for {name}")
        path = folder / matches[0]
        if path.is_symlink() or not path.is_file() or path in images.values():
            raise ValueError(f"Invalid attachment for {name}")
        with path.open("rb") as stream:
            header = stream.read(24)
        if header != b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", 1290, 2796):
            raise ValueError(f"Expected original 1290x2796 PNG for {name}")
        images[name] = path
    out.mkdir()
    for name, path in images.items():
        shutil.copyfile(path, out / (name + ".png"))


if __name__ == "__main__":
    export(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3] if len(sys.argv) == 4 else "reply")
