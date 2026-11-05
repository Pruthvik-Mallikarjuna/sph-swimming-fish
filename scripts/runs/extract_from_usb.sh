#!/usr/bin/env bash
# Extract Ch6 quantities for runs whose fluid VTPs were pruned on the PC: unpack the USB archive to a temporary
# folder, run ch6_extract.py, copy summary/ back to ~/thesis_runs/<run>/ and delete the copy.
#
# Usage (from the thesis repo root): scripts/runs/extract_from_usb.sh <run_id> [<run_id> ...]
#   e.g. scripts/runs/extract_from_usb.sh S2_r{1..10} S2_r{1..10}_rs1000
set -euo pipefail
USB=${USB:-/media/pruthvik/0F70-8396/thesis_runs_SPHinXsim}
RUNS=${RUNS:-$HOME/thesis_runs}
TMP=$RUNS/_tmp_extract
for id in "$@"; do
  [[ -f "$USB/$id.tar" ]] || { echo "no archive $USB/$id.tar"; exit 1; }
  rm -rf "$TMP"; mkdir -p "$TMP"
  tar xf "$USB/$id.tar" -C "$TMP"
  python3 scripts/ch6_extract.py "$TMP/$id"
  rm -rf "$RUNS/$id/summary"
  cp -r "$TMP/$id/summary" "$RUNS/$id/summary"
  rm -rf "$TMP"
done
echo "=== extracted: $# runs ==="
