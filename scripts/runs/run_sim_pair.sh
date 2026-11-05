#!/usr/bin/env bash
# One SPHinXsim fish run pair: continuous run, then restart from step 1000; archives to USB, then prunes fluid VTPs.
# Usage: run_sim_pair.sh <run_id> <expected_projects_commit> [single]
# Writes ~/thesis_runs/<run_id>/ and ~/thesis_runs/<run_id>_rs1000/.
set -euo pipefail
RUN_ID=${1:?run_id}; EXPECT=${2:?commit}; MODE=${3:-multi}
PROJ=${PROJ:-$HOME/SPHinXsim-Projects}
BIN=$PROJ/build-integrated/tests/test_simulation/test_2d_simulation/bin
RUNS=${RUNS:-$HOME/thesis_runs}
USB=${USB:-/media/pruthvik/0F70-8396/thesis_runs_SPHinXsim}
PIN=(); if [[ "$MODE" == single ]]; then PIN=(taskset -c 0); fi

HEAD_NOW=$(git -C "$PROJ" rev-parse --short=8 HEAD)
[[ "$HEAD_NOW" == "${EXPECT:0:8}" ]] || { echo "Projects HEAD is $HEAD_NOW, expected $EXPECT. Stop."; exit 1; }
if [[ -n "$(git -C "$PROJ" status --porcelain --untracked-files=no)" ]]; then echo "Tracked changes in $PROJ. Stop."; exit 1; fi
C=$RUNS/$RUN_ID; R=$RUNS/${RUN_ID}_rs1000
if [[ -e "$C" || -e "$R" ]]; then echo "$C or $R exists already. Use a new run_id."; exit 1; fi
mkdir -p "$C" "$R" "$USB"

meta() {  # $1 = folder, $2 = kind
  {
    echo "run_id: $(basename "$1")"; echo "kind: $2"; echo "mode: $MODE"; echo "date: $(date -Iseconds)"
    echo "projects_head: $(git -C "$PROJ" rev-parse HEAD)"
    echo "binary_sha256: $(sha256sum "$BIN/test_2d_simulation" | cut -d' ' -f1)"
    echo "fish_json_sha256: $(sha256sum "$BIN/input/fish.json" | cut -d' ' -f1)"
    echo "ac_online: $(cat /sys/class/power_supply/A*/online 2>/dev/null | head -1)"
  } > "$1/meta.txt"
}
run() {  # $1 = folder for console/meta; runs in $BIN
  local T0 T1 rc
  T0=$(date +%s.%N); set +e
  ( cd "$BIN" && "${PIN[@]}" ./test_2d_simulation --json input/fish.json ) > "$1/console.txt" 2>&1
  rc=$?; set -e; T1=$(date +%s.%N)
  echo "exit_code: $rc" >> "$1/meta.txt"
  echo "process_wall_s: $(awk -v a="$T0" -v b="$T1" 'BEGIN{printf "%.3f", b-a}')" >> "$1/meta.txt"
  return $rc
}

cp "$PROJ"/project/simulation/2d_cases/fish.json "$PROJ"/project/simulation/2d_cases/*.dat "$BIN/input/"
grep -q '"restore_step": 0' "$BIN/input/fish.json" || { echo "fish.json has no \"restore_step\": 0. Stop."; exit 1; }
rm -rf "$BIN/fish"

meta "$C" continuous
run "$C" || { echo "continuous run $RUN_ID failed, see $C/console.txt"; exit 1; }
grep -o '<body name="[A-Za-z]*" particle_number="[0-9]*"' "$BIN/fish/reload/Reload.xml" > "$C/particle_numbers.txt" || true
cp -r "$BIN/fish/restart" "$C/restart"          # before the restart run rewrites step 1500
cp -r "$BIN/fish/reload" "$C/reload"

# Same build folder: the restart needs fish/reload and fish/restart.
sed -i 's/"restore_step": 0/"restore_step": 1000/' "$BIN/input/fish.json"
meta "$R" restart
set +e; run "$R"; RRC=$?; set -e
sed -i 's/"restore_step": 1000/"restore_step": 0/' "$BIN/input/fish.json"
grep -q "Reading restart files" "$R/console.txt" || echo "WARNING: no 'Reading restart files' line in $R/console.txt"

# The restart run moved the continuous output to output_backup.
mv "$BIN/fish/output_backup" "$C/output"
mv "$BIN/fish/output" "$R/output"
mv "$BIN/fish/restart" "$R/restart"
rm -rf "$BIN/fish"
[[ $RRC -eq 0 ]] || echo "WARNING: restart run of $RUN_ID exited with $RRC"

# Prune the large fluid and relaxation VTPs only after the archive is verified.
for d in "$C" "$R"; do
  n=$(basename "$d")
  tar cf "$USB/$n.tar" -C "$RUNS" "$n"
  if tar -df "$USB/$n.tar" -C "$RUNS" >/dev/null 2>&1; then
    echo "USB OK $n"
    rm -f "$d"/output/WaterBody_*.vtp "$d"/output/*_ite_*.vtp
  else
    echo "USB DIFF $n: nothing pruned"
  fi
done
echo "=== $RUN_ID pair done: continuous $(grep exit_code "$C/meta.txt"), restart exit $RRC; disk: $(df -h ~ | awk 'NR==2{print $4}') free ==="
