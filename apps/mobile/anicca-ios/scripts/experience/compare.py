"""Puts the approved experience and the app side by side: compare.py FOLDER_WITH_APP_PICTURES OUT.html

One file with everything in it, so whoever judges it, a person or an agent, looks at both at once.
"""
import base64
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def picture(path: Path) -> str:
    if not path.is_file():
        return "<p>なし / missing</p>"
    kind = "jpeg" if path.suffix == ".jpg" else "png"
    return f'<img alt="{path.stem}" src="data:image/{kind};base64,{base64.b64encode(path.read_bytes()).decode()}">'


def page(shots: Path) -> str:
    items = json.loads((HERE.parent / "tests/elder-checklist.json").read_text())
    names = sorted({p.stem for p in (HERE / "approved").glob("*.jpg")} | {i["picture"] for i in items if i["picture"]})
    rows = []
    for name in names:
        wants = "".join(f"<li>{i['scene']}：{i['what']}</li>" for i in items if i["picture"] == name)
        rows.append(f"<section><h2>{name}</h2><ul>{wants}</ul><div>{picture(HERE / 'approved' / (name + '.jpg'))}"
                    f"{picture(shots / (name + '.png'))}</div></section>")
    return ("<!doctype html><meta charset=utf-8><title>見本とアプリ</title><style>body{font:16px system-ui;margin:16px}"
            "div{display:flex;gap:12px}img{width:48%;max-width:360px;height:auto;align-self:start}</style>"
            "<h1>左が見本、右がアプリ</h1>" + "".join(rows))


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(page(Path(sys.argv[1])))
