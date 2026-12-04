#!/usr/bin/env bash
# Split big model files into parts that fit on a FAT32 USB drive (max 4 GB per file).
# Also writes SHA256 checksums, so you can check the copy later.
#
# Usage: bash scripts/split_for_usb.sh <model_folder> <usb_folder>
# Example: bash scripts/split_for_usb.sh ~/models/my_pi05 /Volumes/USB/my_pi05
set -euo pipefail
SRC="${1:?model folder}"; DST="${2:?usb folder}"
PART_SIZE="${PART_SIZE:-3900m}"   # a bit under 4 GB, safe for FAT32

mkdir -p "$DST"
DST="$(cd "$DST" && pwd)"          # absolute path
cd "$SRC"
if command -v sha256sum >/dev/null; then SUM="sha256sum"; else SUM="shasum -a 256"; fi
# checksums of the ORIGINAL files (before split)
echo "computing SHA256 (takes a minute for big files) ..."
find . -type f ! -name "SHA256SUMS" -print0 | sort -z | xargs -0 $SUM > "$DST/SHA256SUMS"

find . -type f ! -name "SHA256SUMS" | while read -r f; do
  mkdir -p "$DST/$(dirname "$f")"
  size=$(wc -c < "$f")
  if [ "$size" -gt 4000000000 ]; then
    echo "split: $f ($((size / 1000000)) MB)"
    split -b "$PART_SIZE" "$f" "$DST/$f.part_"
  else
    cp "$f" "$DST/$f"
  fi
done
sync
echo "Done. Now eject the USB safely, then on the Jetson run scripts/join_from_usb.sh"
