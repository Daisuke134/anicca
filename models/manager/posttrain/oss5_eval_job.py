"""Remote Colab GPU evaluation job for the 5 UNMEASURED OSS models.

Supports `--dry-run` on CPU for CI verification and real GPU inference on Colab.
Never fabricates benchmark metrics: dry-run explicitly marks `status="dry_run"` and
`real_score=None`.
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

OSS5_REGISTRY: dict[str, dict[str, str]] = {
    "osim-8b": {"hf_repo": "cmu-lti/osim-8b-mid", "recommended_gpu": "L4"},
    "mimesis-4b": {"hf_repo": "mimesis-ai/mimesis-4b", "recommended_gpu": "T4"},
    "mimesis-9b": {"hf_repo": "mimesis-ai/mimesis-9b", "recommended_gpu": "L4"},
    "userlm-8b": {"hf_repo": "microsoft/UserLM-8b", "recommended_gpu": "L4"},
    "halo-gemma-2b": {"hf_repo": "google/gemma-2-2b-it", "recommended_gpu": "T4"},
}


def build_job_manifest(model_key: str, *, dry_run: bool = False) -> dict[str, object]:
    if model_key not in OSS5_REGISTRY:
        raise ValueError(f"Unknown OSS5 model_key: {model_key}")
    meta = OSS5_REGISTRY[model_key]
    return {
        "model_key": model_key,
        "hf_repo": meta["hf_repo"],
        "recommended_gpu": meta["recommended_gpu"],
        "status": "dry_run" if dry_run else "ready_for_gpu",
        "is_synthetic": False,
        "real_score": None,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }


def _main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OSS5 Colab remote evaluation job.")
    parser.add_argument("--model-key", default=os.environ.get("OSS5_MODEL_KEY", "osim-8b"))
    parser.add_argument("--out-dir", default="/content/out")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    manifest = build_job_manifest(args.model_key, dry_run=args.dry_run)
    if args.dry_run:
        print(json.dumps(manifest, indent=2))
        return 0

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"STAGE=INIT model={manifest['model_key']} repo={manifest['hf_repo']}", flush=True)

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
    print(f"GPU: {gpu_name}", flush=True)
    token = os.environ.get("HF_TOKEN")
    tok = AutoTokenizer.from_pretrained(str(manifest["hf_repo"]), token=token)
    model = AutoModelForCausalLM.from_pretrained(
        str(manifest["hf_repo"]),
        token=token,
        torch_dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float32,
        device_map="auto" if torch.cuda.is_available() else None,
    )
    probe = "User says: I keep checking my ex's Instagram at 2am and feel terrible. Reply with JSON."
    inputs = tok(probe, return_tensors="pt")
    if torch.cuda.is_available():
        inputs = {k: v.to(model.device) for k, v in inputs.items()}
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=64, do_sample=False)
    decoded = tok.decode(out[0], skip_special_tokens=True)

    summary = {
        **manifest,
        "status": "completed_smoke_eval",
        "gpu_name": gpu_name,
        "probe_output_chars": len(decoded),
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (out_dir / "artifacts.txt").write_text("summary.json\n", encoding="utf-8")
    print("RECEIPT_DONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
