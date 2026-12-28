#!/usr/bin/env python3
"""The pictures of a walk on Xcode Cloud, on a machine without Xcode.

    xcode_cloud_shots.py RUN_ID OUT_DIR      needs asc (signed in) and zstd

Each action of the run becomes OUT_DIR/<action name>/<picture name>.png.
"""

import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

PNG = b"\x89PNG"
ZSTD = b"\x28\xb5\x2f\xfd"
NAME = re.compile(rb"V\d+:([A-Za-z0-9-]+)_\d+_[0-9A-F-]{36}\.png")


def pictures(result: Path) -> dict[str, bytes]:
    """A result bundle holds its pictures under an id, and records that give each id a file name."""
    images, records = {}, []
    with zipfile.ZipFile(result) as bundle:
        for item in bundle.infolist():
            if "/Data/data." not in item.filename or not item.file_size:
                continue
            body = bundle.read(item)
            if body.startswith(ZSTD):
                body = subprocess.run(["zstd", "-dcq"], input=body, capture_output=True, check=True).stdout
            if body.startswith(PNG):
                images[item.filename.rsplit("/data.", 1)[1].encode()] = body
            else:
                records.append(body)
    found = {}
    for body in records:
        names = list(NAME.finditer(body))
        for index, name in enumerate(names):
            # The id of the picture follows its name, before the next name.
            end = names[index + 1].start() if index + 1 < len(names) else len(body)
            for key in re.findall(rb"0~[A-Za-z0-9_=-]+", body[name.end():end]):
                if key in images:
                    found[name.group(1).decode()] = images[key]
                    break
    return found


def asc(*words: str) -> dict:
    done = subprocess.run(["asc", "xcode-cloud", *words], stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def main(run: str, out: Path) -> None:
    for action in asc("actions", "--run-id", run)["data"]:
        folder = out / action["attributes"]["name"].split(" ")[0]
        folder.mkdir(parents=True, exist_ok=True)
        for item in asc("artifacts", "list", "--action-id", action["id"])["data"]:
            made = item["attributes"]
            if made["fileType"] != "RESULT_BUNDLE" or "build-for-testing" in made["fileName"]:
                continue
            with tempfile.TemporaryDirectory() as place:
                result = Path(place) / "result.zip"
                asc("artifacts", "download", "--id", item["id"], "--path", str(result))
                shots = pictures(result)
            for name, body in shots.items():
                (folder / f"{name}.png").write_bytes(body)
            print(folder, len(shots))


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
