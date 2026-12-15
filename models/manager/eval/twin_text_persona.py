"""Developer replay using only the public, CC BY 4.0 Twin-2K-500 release."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from math import sqrt
from statistics import fmean, stdev
from urllib.parse import quote
from urllib.request import urlopen

from models.manager.eval import public_sim_benchmarks as bench

REPO = "https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500"
REV = "f883165a3026fde855dfd448e0cd16443ab257b6"
FOLDER = ("LLM_simulation_results/llm_simulations_all_specifications/"
          "Text Persona - GPT4.1-mini/csv_comparison/csv_formatted_label/")
CATALOG = "question_catalog_and_human_response_csv/wave4_response_label.csv"
REFERENCE = FOLDER + "responses_wave4_label_formatted.csv"
PREDICTIONS = FOLDER + "responses_llm_imputed_label_formatted.csv"
BASE_HASHES = {
    "README.md": "9f71a028d2510476cdb3dd365f4525e7b7cc0736f17939adcfeae9bf91a52d4b",
    CATALOG: "02eb7eeff000406ff70c954565dada7a4a8d997c2f8152aec8d32a1e719e3681",
    REFERENCE: "e725ed6c878d87acce2d3f5c795e065603575808c7beaa0fba8f7f4a2d89482e",
    PREDICTIONS: "77a2aebddd26efb1b749f688faeafec4ecca0046ab12539ccd461fcb6f0cfe90",
}
SCORER_HASH = "575ab7cb685891dd46132cf2001ddedbc3197b1329405e9ffc5276f4f18a2b94"
YES = "Yes, I would purchase the product"
NO = "No, I would not purchase the product"


def digest_checked(data, expected):
    if sha256(data).hexdigest() != expected:
        raise ValueError("source digest mismatch")
    return data


def index_rows(rows, key, columns):
    result = {}
    for row in rows:
        pid = row.get(key)
        if not pid or not pid.strip() or pid in result:
            raise ValueError("missing or duplicate key")
        values = [row.get(col) for col in columns]
        if any(v not in (YES, NO) for v in values):
            raise ValueError("missing or unknown response label")
        result[pid] = tuple(int(v == YES) for v in values)
    return result


def compare(catalog, reference, predicted, scorer):
    if catalog != reference or catalog.keys() != predicted.keys() or len(catalog) < 2:
        raise ValueError("panel or crosswalk mismatch")
    widths = {len(r) for source in (reference, predicted) for r in source.values()}
    if len(widths) != 1 or 0 in widths:
        raise ValueError("unpaired items")
    items = []
    for j in range(widths.pop()):
        human = [reference[i][j] for i in reference]
        model = [predicted[i][j] for i in reference]
        if len(set(human)) < 2:
            raise ValueError("constant reference")
        stats = scorer(human, model)
        n, h, m = len(human), sum(human), sum(model)
        # Moving each person's entire prediction vector together, each pair
        # occurs equally often over all permutations (fixed points included).
        expected = (h * m + (n - h) * (n - m)) / (n * n)
        items.append({
            "human_yes": h, "predicted_yes": m,
            "shuffle_expectation": expected,
            "item": j + 1,
            "agreement": fmean(a == b for a, b in zip(human, model)),
            "variance_ratio": stats["variance_ratio"],
            "w1": stats["emd_w1"],
            "in_band": stats["passed_variance_gate"],
        })
    return {
        "participants": len(catalog),
        "paired_responses": len(catalog) * len(items),
        "catalog_reference_mismatches": 0,
        "items_in_variance_band": sum(r["in_band"] for r in items),
        **{f"mean_{k}": fmean(r[k] for r in items) for k in ("agreement", "variance_ratio", "w1", "shuffle_expectation")},
        "items": items,
    }


GPT, GEM = "GPT4.1-mini", "Gemini-Flash2.5"
MAPPING = "LLM_simulation_results/wave4_formatted_to_catalog_mapping.json"
HISTORY = REFERENCE.replace("_wave4_", "_wave1_3_")
HASHES = {
    **BASE_HASHES,
    MAPPING: "345f7f6645f80dc23bcb423a9bb7c5ae77dbbd17fe572472fdfeb252bdcfc2c7",
    HISTORY: "ca0f87657541328df644b127d5af3c01fed9ee2663e526cfc1b69315ff594c4c",
    PREDICTIONS.replace(GPT, GEM): "70701d7ffe21c8b615e4398223ba53d231ab9f05679dde9f8ff0279e9c827bdd",
}
for source in (HISTORY, REFERENCE):
    HASHES[source.replace(GPT, GEM)] = HASHES[source]
COLUMNS = [f"{i}_Q295" for i in range(1, 41)]
CATALOG_COLUMNS = [f"QID9_{i}" for i in range(1, 41)]


def public_file(name):
    expected = HASHES[name]
    with urlopen(f"{REPO}/resolve/{REV}/{quote(name)}", timeout=40) as response:
        return digest_checked(response.read(), expected)


def fetch(name):
    return public_file(name).decode("utf-8-sig")


def validate_mapping(rows):
    expected = dict(zip(COLUMNS, CATALOG_COLUMNS))
    found = [(r['formatted_column'], r['catalog_csv_column']) for r in rows
             if r['formatted_column'] in expected]
    if len(found) != len(expected) or dict(found) != expected:
        raise ValueError("catalog mapping differs")


def validate_headers(headers):
    if (len(headers) != 3 or len(headers[0]) != len(COLUMNS)
            or not all(text and text.strip() for text in headers[0])
            or len(set(headers[0])) != len(COLUMNS)
            or any(h != headers[0] for h in headers)):
        raise ValueError("question descriptions differ")


def paired(truth, gpt, gem):
    if len(truth) < 2 or truth.keys() != gpt.keys() or truth.keys() != gem.keys():
        raise ValueError("different participants")
    differences = []
    for pid, actual in truth.items():
        if not actual or len(actual) != len(gpt[pid]) or len(actual) != len(gem[pid]):
            raise ValueError("different item counts")
        differences.append(fmean((b == y) - (a == y) for y, a, b in zip(actual, gpt[pid], gem[pid])))
    delta = fmean(differences)
    margin = 1.96 * stdev(differences) / sqrt(len(differences))
    return {"agreement_difference": delta, "approx_person_ci95": [delta - margin, delta + margin]}


def panels(truth, gpt, gem):
    """Retain the original 20-item slice as well as the complementary slice."""
    tables = (truth, gpt, gem)
    if any(len(row) != 40 for table in tables for row in table.values()):
        raise ValueError("expected all 40 purchase-intent items")
    result = {"all": paired(*tables)}
    for label, start in (("first_20", 0), ("last_20", 20)):
        result[label] = paired(*(
            {pid: row[start:start + 20] for pid, row in table.items()}
            for table in tables
        ))
    return result


def formatted(raw):
    rows = csv.DictReader(StringIO(raw.decode("utf-8-sig")))
    if not rows.fieldnames or len(set(rows.fieldnames)) != len(rows.fieldnames):
        raise ValueError("empty or duplicate CSV header")
    header = next(rows)
    if header["TWIN_ID"] != "TWIN_ID":
        raise ValueError("missing metadata")
    return [header[c] for c in COLUMNS], index_rows(rows, "TWIN_ID", COLUMNS)


def run():
    digest_checked(Path(bench.__file__).read_bytes(), SCORER_HASH)
    card = fetch("README.md")
    if "license:\n- cc-by-4.0" not in card or not all(m in card for m in [GPT, GEM]):
        raise ValueError("dataset license or model coverage not confirmed")
    validate_mapping(json.loads(public_file(MAPPING)))
    human = index_rows(csv.DictReader(StringIO(fetch(CATALOG))), "pid", CATALOG_COLUMNS)
    if len(human) != 2058:
        raise ValueError("unexpected cohort")
    # Both copies must have the same pinned digest. No profile fields are extracted.
    public_file(HISTORY)
    public_file(HISTORY.replace(GPT, GEM))
    public_file(REFERENCE.replace(GPT, GEM))
    descriptor, reference = formatted(public_file(REFERENCE))
    gpt_header, gpt = formatted(public_file(PREDICTIONS))
    gem_header, gem = formatted(public_file(PREDICTIONS.replace(GPT, GEM)))
    validate_headers([descriptor, gpt_header, gem_header])
    reports = {name: compare(human, reference, predictions, bench.score_twin_2k_500)
               for name, predictions in [(GPT, gpt), (GEM, gem)]}
    return {
        "use": "development_replay_only",
        "dataset": f"{REPO}/tree/{REV}", "license": "CC-BY-4.0",
        "condition": "Text Persona", "target": "Wave 4 purchase intent",
        "generation_budget_equivalence_verified": False,
        "new_model_calls": 0, "l3_core_cases_added": 0,
        "source_sha256": HASHES, "scorer_sha256": SCORER_HASH,
        "models": reports, "Gemini_minus_GPT": panels(human, gpt, gem),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
