"""Isolate a time prefix of the public hybrid study before offline generation."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

from . import collective_risk as cr

SOURCE = "03a2a2fccb7b72d41f660c26f6a2c10b7ba8e78ebaff38e6b01fd9368b536588"


def require(ok):
    if not ok:
        raise ValueError("unexpected study input")


def order(index):
    # Original CSV order places the three humans first. Never keep that convention.
    return sorted(range(6), key=lambda j: hashlib.sha256(f"6561426/{index}/{j}".encode()).digest())


def source(path):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SOURCE)
    return csv.DictReader(io.StringIO(raw.decode()), delimiter=";")


def inputs(rows):
    teams = {}
    for row in rows:
        t = int(row["round"])
        if t > 5:
            continue
        require(t > 0 and row["group"] and row["player"])
        seat = teams.setdefault(row["group"], {}).setdefault(row["player"], {})
        require(t not in seat)
        seat[t] = int(row["actions"])
    histories = []
    for i, seats in enumerate(teams.values()):
        require(len(seats) == 6 and all(len(s) == 5 for s in seats.values()))
        players = list(seats.values())
        histories.append([[players[j][t] for j in order(i)] for t in range(1, 6)])
    validate(histories)
    return histories


def prompt(past):
    return cr.prompt(past).replace("Six humans", "Six players (three humans, three programmed agents)")


def validate(histories):
    require(type(histories) is list and len(histories) == 16)
    for past in histories:
        require(type(past) is list and len(past) == 5)
        for row in past:
            require(type(row) is list and len(row) == 6)
            require(all(type(v) is int and v in cr.ACTIONS for v in row))
    require(len({prompt(past) for past in histories}) == 16)


def fingerprint(histories):
    return hashlib.sha256(json.dumps([prompt(h) for h in histories]).encode()).hexdigest()


def run(histories, weights, adapter):
    validate(histories)
    predictions, version = cr.infer([prompt(h) for h in histories], weights, adapter, threads=2)
    require(len(predictions) == len(histories))
    return dict(source=SOURCE, prompts=fingerprint(histories), base=cr.BASE,
                adapter=cr.ADAPTER if adapter else None, runtime=version, forecasts=predictions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--adapter", type=Path)
    args = parser.parse_args()
    if args.weights:
        result = run(json.loads(args.file.read_bytes()), args.weights, args.adapter)
    else:
        result = inputs(source(args.file))
    print(json.dumps(result, indent=2))
