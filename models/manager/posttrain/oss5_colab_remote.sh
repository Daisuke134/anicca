#!/usr/bin/env bash
# Detached + poll Colab GPU runner for the 5 UNMEASURED OSS models:
#   osim-8b, mimesis-4b, mimesis-9b, userlm-8b, halo-gemma-2b
#
# Follows `team/bench/colab/clinging_v4_remote.sh` (detached Popen, <3 min CLI calls,
# auto-stop + `colab usage` check, never sleeps waiting for GPU).
#
# Usage:
#   bash models/manager/posttrain/oss5_colab_remote.sh list
#   bash models/manager/posttrain/oss5_colab_remote.sh --dry-run [L4|T4|A100] [model_key]
#   HF_TOKEN=... bash models/manager/posttrain/oss5_colab_remote.sh start [L4|T4|A100] [model_key]
#   bash models/manager/posttrain/oss5_colab_remote.sh poll [model_key]
#   bash models/manager/posttrain/oss5_colab_remote.sh fetch [model_key]
#   bash models/manager/posttrain/oss5_colab_remote.sh stop [model_key]
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || cd "$SCRIPT_DIR/../../.." && pwd)"
BASE_ST="$ROOT/artifacts/.oss5_colab_bg"
CMD="${1:-list}"

resolve_model_repo() {
  case "$1" in
    osim-8b)       echo "cmu-lti/osim-8b-mid" ;;
    mimesis-4b)    echo "mimesis-ai/mimesis-4b" ;;
    mimesis-9b)    echo "mimesis-ai/mimesis-9b" ;;
    userlm-8b)     echo "microsoft/UserLM-8b" ;;
    halo-gemma-2b) echo "google/gemma-2-2b-it" ;;
    *) return 1 ;;
  esac
}

default_gpu_for_model() {
  case "$1" in
    osim-8b|mimesis-9b|userlm-8b) echo "L4" ;;
    mimesis-4b|halo-gemma-2b)     echo "T4" ;;
    *) echo "L4" ;;
  esac
}

list_models() {
  cat <<'EOF'
osim-8b       cmu-lti/osim-8b-mid      L4
mimesis-4b    mimesis-ai/mimesis-4b    T4
mimesis-9b    mimesis-ai/mimesis-9b    L4
userlm-8b     microsoft/UserLM-8b      L4
halo-gemma-2b google/gemma-2-2b-it     T4
EOF
}

if [ "$CMD" = "list" ]; then
  list_models
  exit 0
fi

if [ "$CMD" = "--dry-run" ]; then
  GPU="${2:-L4}"
  MODEL_KEY="${3:-osim-8b}"
  REPO="$(resolve_model_repo "$MODEL_KEY")" || { echo "UNKNOWN_MODEL=$MODEL_KEY" >&2; exit 2; }
  REC_GPU="$(default_gpu_for_model "$MODEL_KEY")"
  cat <<EOF
{"mode":"dry_run","model_key":"$MODEL_KEY","hf_repo":"$REPO","gpu":"$GPU","recommended_gpu":"$REC_GPU","job_script":"$SCRIPT_DIR/oss5_eval_job.py","auto_stop":true,"detached":true}
EOF
  exit 0
fi

MODEL_KEY="${3:-${2:-osim-8b}}"
if [ "$CMD" = "poll" ] || [ "$CMD" = "fetch" ] || [ "$CMD" = "stop" ]; then
  MODEL_KEY="${2:-osim-8b}"
fi

REPO="$(resolve_model_repo "$MODEL_KEY")" || { echo "UNKNOWN_MODEL=$MODEL_KEY" >&2; exit 2; }
ST="$BASE_ST/$MODEL_KEY"
mkdir -p "$ST" || exit 1
S="$( [ -f "$ST/session" ] && cat "$ST/session" || true )"
CFG="$( [ -f "$ST/cfg" ] && cat "$ST/cfg" || true )"
C="${CFG:+colab --config $CFG}"; C="${C:-colab}"

stop_session() {
  if ! $C stop -s "$S" >/dev/null 2>&1; then
    echo "STOP_FAILED session=$S may still be billed; retry stop" >&2
    return 1
  fi
  rm -f "$ST/session" "$ST/cfg"
  colab usage || true
}

case "$CMD" in
  start)
    [ -z "$S" ] || { echo "PENDING_SESSION=$S; fetch or stop first"; exit 3; }
    [ -n "${HF_TOKEN:-}" ] || { echo "NEED HF_TOKEN in env"; exit 2; }
    GPU="${2:-$(default_gpu_for_model "$MODEL_KEY")}"
    S="oss5-${MODEL_KEY}-$(date +%Y%m%d-%H%M%S)"
    CFG="/tmp/$S.json"
    C="colab --config $CFG"
    echo "$S" > "$ST/session" && echo "$CFG" > "$ST/cfg" || exit 1
    $C new -s "$S" --gpu "$GPU" > "$ST/new.log" 2>&1 || {
      echo "NO_GPU_ALLOC"
      tail -5 "$ST/new.log"
      rm -f "$ST/session" "$ST/cfg"
      exit 4
    }
    printf '%s\n' 'import os; [os.makedirs(p,exist_ok=True) for p in ["/content/job","/content/out"]]' \
      | $C exec -s "$S" --timeout 90 >/dev/null 2>&1
    $C upload -s "$S" "$SCRIPT_DIR/oss5_eval_job.py" /content/job/oss5_eval_job.py >/dev/null 2>&1 || {
      echo "UPLOAD_FAIL"
      stop_session || true
      exit 5
    }
    ENVS=(
      --env "HF_TOKEN=$HF_TOKEN"
      --env "OSS5_MODEL_KEY=$MODEL_KEY"
      --env "OSS5_HF_REPO=$REPO"
    )
    printf '%s\n' 'import subprocess,sys
log=open("/content/out/job.log","w")
p=subprocess.Popen([sys.executable,"-u","/content/job/oss5_eval_job.py"],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
print("LAUNCHED_PID",p.pid)' \
      | $C exec -s "$S" --timeout 120 "${ENVS[@]}"
    echo "STARTED session=$S model=$MODEL_KEY repo=$REPO gpu=$GPU"
    ;;
  poll)
    [ -n "$S" ] || { echo "NO_SESSION model=$MODEL_KEY"; exit 0; }
    printf '%s\n' 'import os,subprocess
log="/content/out/job.log"
lines=open(log).readlines() if os.path.exists(log) else []
print("LINES",len(lines))
print("KEY:\n"+"".join([l for l in lines if any(k in l for k in ["STAGE=","GPU:","RECEIPT_DONE","Traceback","Error"])][-10:]))
ps=subprocess.run(["bash","-lc","ps -eo pid,etime,pcpu,cmd | grep oss5_eval_job | grep -v grep"],capture_output=True,text=True)
print("PS:",ps.stdout.strip() or "NONE")
print("SUMMARY",os.path.isfile("/content/out/summary.json"))' \
      | $C exec -s "$S" --timeout 90 2>&1 | grep -vE '^\[colab\]|^$'
    ;;
  fetch)
    [ -n "$S" ] || { echo "NO_SESSION model=$MODEL_KEY"; exit 0; }
    R="$ROOT/artifacts/oss5_runs/$S"
    mkdir -p "$R" || exit 1
    $C download -s "$S" "/content/out/artifacts.txt" "$R/artifacts.txt" >/dev/null 2>&1 || true
    if [ -f "$R/artifacts.txt" ]; then
      while IFS= read -r f; do
        [ -n "$f" ] || continue
        $C download -s "$S" "/content/out/$f" "$R/$f" >/dev/null 2>&1 || echo "MISSING $f" >&2
      done < "$R/artifacts.txt"
    fi
    $C download -s "$S" "/content/out/job.log" "$R/job.log" >/dev/null 2>&1 || true
    [ -f "$R/summary.json" ] || {
      echo "FETCH_INCOMPLETE session=$S may still be running or billed" >&2
      exit 6
    }
    echo "RUN_DIR=$R"
    cat "$R/summary.json"
    stop_session || exit 7
    ;;
  stop)
    [ -n "$S" ] || { echo "NO_SESSION model=$MODEL_KEY"; exit 0; }
    stop_session || exit 7
    ;;
  *)
    echo "usage: $0 {list|--dry-run [GPU] [model_key]|start [L4|T4|A100] [model_key]|poll [model_key]|fetch [model_key]|stop [model_key]}" >&2
    exit 2
    ;;
esac
