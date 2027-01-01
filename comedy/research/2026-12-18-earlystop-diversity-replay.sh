# In an isolated directory with frozen manifest, prior data, matching local model and prior30 adapter. No downloads.
set -euo pipefail
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONIOENCODING=utf-8
MODEL="$(python3 -c 'import json;print(json.load(open("freeze.json"))["model"])')"
mlx_lm.lora --model "$MODEL" --train --data data --mask-prompt --num-layers 4 --batch-size 1 --iters 30 --learning-rate 0.0001 --steps-per-report 5 --steps-per-eval 5 --val-batches 4 --max-seq-length 512 --seed 42 --adapter-path adapter --save-every 5 2>&1 | tee train.log
echo 0 > train.exit
python infer.py
echo 0 > infer.exit
