#!/bin/bash
# Apple Silicon sensitivity check. Run from the repository root.
set -eu
mode=${1:-off}
case "$mode" in off|on) ;; *) echo 'expected off or on' >&2; exit 2 ;; esac
py=${PYTHON:-python3.12}
root=$("$py" -B -c 'import sklearn, pathlib; print(pathlib.Path(sklearn.__file__).parent)')
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
# Keep the wheel intact. Only the criterion extension differs between runs.
cp -cR "$root" "$scratch/sklearn"
src=$scratch/sklearn/tree/_criterion
"$py" -B -m cython --cplus -3 -X boundscheck=False -X wraparound=False \
    -X cdivision=True -X initializedcheck=False -X nonecheck=False \
    -I "$scratch" "$src.pyx" -o "$scratch/criterion.cpp"
ext=$("$py" -B -c 'import sysconfig; print(sysconfig.get_config_var("EXT_SUFFIX"))')
clang++ -O2 "-ffp-contract=$mode" -std=c++17 -bundle -undefined dynamic_lookup \
    -I"$("$py" -B -c 'import sysconfig; print(sysconfig.get_path("include"))')" \
    -I"$("$py" -B -c 'import numpy; print(numpy.get_include())')" \
    "$scratch/criterion.cpp" -o "$src$ext"
PYTHONPATH="$scratch${PYTHONPATH:+:$PYTHONPATH}" "$py" -B - "$mode" "$src$ext" <<'PY'
import json
import sys
from pathlib import Path
from sklearn.tree import _criterion
from models.manager.eval.psych101_history_model import run

if not Path(_criterion.__file__).samefile(sys.argv[2]):
    raise SystemExit("compiled criterion was not loaded")
report = run()
print(json.dumps(dict(contraction=sys.argv[1], matches_archive=report["matches_archive"],
                      score=report["score"], misses=len(report["misses"]),
                      vs_repeat=report["paired"]["last_choice_repeat"])))
sys.exit(0 if report["matches_archive"] else 1)
PY
