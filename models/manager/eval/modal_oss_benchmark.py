"""Run the Spec 5 Step 1 simulator benchmark for open-weights models on one Modal L4 GPU.

Same 20 cases, prompt and parser as the Ampersand rows (models/manager/eval/simulator_benchmark.py,
--local-oss path). Only measured numbers come out; a model that fails to load stays UNMEASURED.

Requirements: a Modal workspace with a Secret named hf-manager-models (HF_TOKEN), the same one
manager-befm4-modal-probe.yml uses. Run (manual only, never on push/PR):

    modal run models/manager/eval/modal_oss_benchmark.py
    modal run models/manager/eval/modal_oss_benchmark.py --models mimesis-4b,osim-8b

Cost guard: one L4 container at a time, at most MAX_MODELS models, each call capped at
PER_MODEL_TIMEOUT_S. Modal lists L4 at $0.000206/s (https://modal.com/pricing), so the hard
ceiling is about 4 x 12 min x $0.74/h = $0.59; a normal run is about 30 min (~$0.40).
"""
import json
import os
from pathlib import Path

import modal

APP_NAME = "anicca-oss-simulator-benchmark"
GPU = "L4"
PER_MODEL_TIMEOUT_S = 12 * 60
MAX_MODELS = 4
DEFAULT_MODELS = ("osim-8b", "mimesis-4b", "mimesis-9b", "userlm-8b")
L4_USD_PER_SECOND = 0.000206

_REPO_ROOT = Path(__file__).resolve().parents[3]

app = modal.App(APP_NAME)
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install(
        "torch>=2.5,<3", "transformers>=4.56,<5", "accelerate>=1.0,<3",
        "safetensors>=0.5", "huggingface_hub>=0.29",
    )
    .add_local_dir(_REPO_ROOT / "models" / "manager" / "eval", remote_path="/repo/models/manager/eval")
    .add_local_dir(_REPO_ROOT / "evals" / "promptfoo", remote_path="/repo/evals/promptfoo")
)
cache = modal.Volume.from_name("anicca-oss-sim-cache", create_if_missing=True)
hf_secret = modal.Secret.from_name("hf-manager-models", required_keys=["HF_TOKEN"])


def cost_ceiling_usd(n_models):
    """Worst-case GPU spend if every model call runs to its timeout."""
    return round(n_models * PER_MODEL_TIMEOUT_S * L4_USD_PER_SECOND, 2)


def validate_models(names, registry):
    names = [n.strip() for n in names if n.strip()]
    if not names:
        raise ValueError("no models given")
    if len(names) > MAX_MODELS:
        raise ValueError(f"at most {MAX_MODELS} models per run (cost guard)")
    unknown = [n for n in names if n not in registry]
    if unknown:
        raise ValueError(f"unknown models: {unknown}")
    return names


@app.function(
    image=image, gpu=GPU, timeout=PER_MODEL_TIMEOUT_S, cpu=4.0, memory=32768,
    secrets=[hf_secret], volumes={"/hf-cache": cache}, max_containers=1,
)
def run_one_model(oss_name: str) -> dict:
    import sys

    os.environ["HF_HOME"] = "/hf-cache"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    sys.path.insert(0, "/repo")
    from models.manager.eval import simulator_benchmark as sb

    mid = sb.local_transformers_id(oss_name)
    if not mid:
        return {"model": oss_name, "result": None, "error": "no transformers weights id"}
    res = sb.run_simulator_benchmark(
        sb.ANICCA_FULL_BENCHMARK_CASES,
        {oss_name: lambda c: sb.call_local_transformers(c, hf_model_id=mid)},
        max_workers=1,
    )
    cache.commit()
    return {"model": oss_name, "result": res[oss_name], "error": None}


@app.local_entrypoint()
def main(models: str = ",".join(DEFAULT_MODELS), out_json: str = "oss-benchmark-receipt.json"):
    import sys

    sys.path.insert(0, str(_REPO_ROOT))
    from models.manager.eval import simulator_benchmark as sb

    names = validate_models(models.split(","), sb.OSS_SIMULATOR_REGISTRY)
    print(f"[modal_oss_benchmark] {len(names)} models on {GPU}; cost ceiling ${cost_ceiling_usd(len(names))}")
    results = {}
    for name in names:  # sequential: one GPU container at a time
        try:
            out = run_one_model.remote(name)
            results[name] = out["result"]
            if out["error"]:
                print(f"[modal_oss_benchmark] {name}: {out['error']}", file=sys.stderr)
        except Exception as exc:  # load failure / timeout stays UNMEASURED
            results[name] = None
            print(f"[modal_oss_benchmark] {name}: {exc}", file=sys.stderr)
    sb.write_benchmark_receipt_json(results, out_json, suite_name="full-oss-modal-l4")
    print(sb.render_markdown_table(results))
    print(json.dumps({"receipt": out_json}))
