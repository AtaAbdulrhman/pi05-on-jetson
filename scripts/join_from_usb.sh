#!/usr/bin/env bash
# Join split parts back into the original files and check SHA256.
#
# Usage: bash scripts/join_from_usb.sh <usb_folder> <model_folder>
# Example: bash scripts/join_from_usb.sh /media/$USER/USB/my_pi05 ~/models/my_pi05
set -euo pipefail
SRC="${1:?usb folder}"; DST="${2:?model folder}"

mkdir -p "$DST"
DST="$(cd "$DST" && pwd)"          # absolute path
cd "$SRC"
# copy normal files
find . -type f ! -name "*.part_*" -print0 | while IFS= read -r -d '' f; do
  mkdir -p "$DST/$(dirname "$f")"; cp "$f" "$DST/$f"
done
# join split files (parts are named .part_aa, .part_ab, ... so sort order is correct)
find . -type f -name "*.part_aa" | while read -r first; do
  orig="${first%.part_aa}"
  echo "join: $orig"
  mkdir -p "$DST/$(dirname "$orig")"
  cat "$orig".part_* > "$DST/$orig"
done

cd "$DST"
echo "checking SHA256 ..."
if command -v sha256sum >/dev/null; then sha256sum -c --quiet SHA256SUMS; else shasum -a 256 -c --quiet SHA256SUMS; fi \
  && echo "ALL FILES OK" \
  || { echo "CHECKSUM ERROR: copy the bad file again"; exit 1; }
rm -f SHA256SUMS
