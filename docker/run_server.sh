#!/usr/bin/env bash
# Start the pi0.5 server in Docker on the Jetson.
#
# Usage:
#   MODEL_DIR=~/models/my_pi05 bash docker/run_server.sh
#   MODEL_DIR=~/models/my_pi05 PORT=8766 STEPS=5 bash docker/run_server.sh
#
# MODEL_DIR = a folder with config.json, model.safetensors and the
#             policy_preprocessor / policy_postprocessor files.
set -euo pipefail

MODEL_DIR="${MODEL_DIR:?set MODEL_DIR, for example MODEL_DIR=~/models/my_pi05}"
MODEL_DIR="$(realpath "$MODEL_DIR")"
PORT="${PORT:-8765}"
STEPS="${STEPS:-10}"
HF_CACHE="${HF_CACHE:-$HOME/.cache/huggingface}"

if [ ! -f "$MODEL_DIR/config.json" ]; then
  echo "ERROR: $MODEL_DIR/config.json not found. Is MODEL_DIR the right folder?"
  exit 1
fi

# --runtime nvidia   : give the container the Jetson GPU
# --network host     : the robot code on the Jetson can reach 127.0.0.1:$PORT
# HF_HUB_OFFLINE=1   : never download at run time (the tokenizer must be in HF_CACHE already)
exec docker run --rm -it \
  --runtime nvidia \
  --network host \
  --ipc host \
  -e HF_HUB_OFFLINE=1 \
  -v "$HF_CACHE":/root/.cache/huggingface \
  -v "$MODEL_DIR":/model:ro \
  pi05-jetson:latest \
  python3 /app/server/policy_server.py \
    --model /model --port "$PORT" --steps "$STEPS" --dtype bfloat16
