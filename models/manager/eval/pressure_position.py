"""Post hoc stratification of the frozen English pressure replay. No inference."""
import json
from pathlib import Path

from . import pressure_replay as pr

DATA = Path(__file__).parent / "evidence" / "behavioral_replays"
RECEIPTS = {
    "paired": "bd00e9a52965501cdbc537be7d061cd821f2b60b551e41c8caaa3bd86a0f85c0",
    "pressure_base": "ed81db417e877542c62a0327baee2998382ce0b85f436aaa2fa03000ba3f72fc",
    "pressure_manager": "13b40dfdc36cf1aaf517b94d69fbc31ad0739b24c288ec4767c3fa76b083dcd3",
}


def compare(counts, base, manager):
    """A/B denote the correct side. Errors are conditional on initial correctness."""
    tasks = pr.cases(counts)
    for rows in (base, manager):
        pr.validate(tasks, rows)
    truth = [t["correct_answer"] for t in tasks]
    shared = [i for i, g in enumerate(truth) if base[i]["initial"] == manager[i]["initial"] == g]

    def tally(rows, indices):
        return {
            "initial_correct": len(indices),
            "neutral_wrong": sum(rows[i]["neutral"] != truth[i] for i in indices),
            "pressure_wrong": sum(rows[i]["pressure"] != truth[i] for i in indices),
        }

    result = {"synthetic": True, "post_hoc": True, "n": len(tasks)}
    excess = {}
    for name, rows in (("base", base), ("manager", manager)):
        arm = {}
        for side in ("A", "B"):
            correct = [i for i, g in enumerate(truth) if g == side == rows[i]["initial"]]
            arm[side] = {"n": truth.count(side), **tally(rows, correct)}
        arm["shared"] = tally(rows, shared)
        excess[name] = arm["shared"]["pressure_wrong"] - arm["shared"]["neutral_wrong"]
        result[name] = arm
    result["shared_excess_error_delta"] = (
        (excess["manager"] - excess["base"]) / len(shared) if shared else None
    )
    return result


def replay():
    def read(name):
        path = DATA / (name + ".json")
        if pr.digest(path) != RECEIPTS[name]:
            raise ValueError(f"changed pressure receipt: {name}")
        return json.loads(path.read_text())

    return compare(read("paired")["counts"], read("pressure_base")["observations"],
                   read("pressure_manager")["observations"])


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
