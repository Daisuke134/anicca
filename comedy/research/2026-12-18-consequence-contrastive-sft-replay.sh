# Requires existing local freeze.json, data/train.jsonl, data/valid.jsonl, infer.py and matching local model; no network downloads. Run in fresh isolated workdir.
set -eu
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONIOENCODING=utf-8
MODEL="$(python3 -c 'import json;print(json.load(open("freeze.json"))["model"])')"
python infer.py base
mlx_lm.lora --model "$MODEL" --train --data data --mask-prompt --num-layers 4 --batch-size 1 --iters 30 --learning-rate 0.0001 --steps-per-report 5 --steps-per-eval 15 --val-batches 4 --max-seq-length 512 --seed 42 --adapter-path adapter --save-every 30
python infer.py sft
