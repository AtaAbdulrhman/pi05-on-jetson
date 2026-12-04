#!/usr/bin/env bash
# Download a trained model + the PaliGemma tokenizer, so the server can run offline.
#
# Usage: bash scripts/download_model.sh <hf_user/model_name> [local_folder]
# Example: bash scripts/download_model.sh your-name/pi05_pick_cube ~/models/pi05_pick_cube
#
# Before: pip install -U huggingface_hub ; hf auth login
#         and accept the license on https://huggingface.co/google/paligemma-3b-pt-224
set -euo pipefail
REPO="${1:?hf model id}"
DST="${2:-$HOME/models/$(basename "$REPO")}"

hf download "$REPO" --local-dir "$DST"
# pi0.5 uses the PaliGemma tokenizer. Put it in the cache for offline use.
hf download google/paligemma-3b-pt-224 --include "tokenizer*" --include "special_tokens_map.json" --include "*.model"

echo
echo "Model is in: $DST"
ls -lh "$DST"
