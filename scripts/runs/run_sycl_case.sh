#!/usr/bin/env bash
# Run one SYCL fish case on the frozen code, in its own folder under $RUNS.
# Usage: run_sycl_case.sh <run_id> <gpu|cpu|host1> [<restart_step> <src_run>]
# gpu and cpu use build_sycl; host1 uses build, pinned to one core (CORE, default 23).
set -euo pipefail

RUN_ID=${1:?run_id}; MODE=${2:?gpu|cpu|host1}; RSTEP=${3:-0}; SRC_RUN=${4:-}
SRC_ROOT=${SRC_ROOT:-$HOME/sphinxsys}
RUNS=${RUNS:-$HOME/thesis_runs}
CORE=${CORE:-23}
FREEZE=1612330e4
REL=tests/tests_sycl/2d_examples/test_2d_flow_stream_around_fish_sycl/bin/test_2d_flow_stream_around_fish_sycl

case "$MODE" in
  gpu)   BIN=$SRC_ROOT/build_sycl/$REL; export ONEAPI_DEVICE_SELECTOR=cuda:gpu;   PIN=() ;;
  cpu)   BIN=$SRC_ROOT/build_sycl/$REL; export ONEAPI_DEVICE_SELECTOR=opencl:cpu; PIN=() ;;
  host1) BIN=$SRC_ROOT/build/$REL;      unset ONEAPI_DEVICE_SELECTOR || true;    PIN=(taskset -c "$CORE") ;;
  *) echo "mode must be gpu, cpu or host1"; exit 1 ;;
esac
export SYCL_CACHE_PERSISTENT=1
export SYCL_CACHE_DIR=$HOME/.cache/sycl_thesis
mkdir -p "$SYCL_CACHE_DIR"

HEAD_NOW=$(git -C "$SRC_ROOT" rev-parse --short=9 HEAD)
[[ "$HEAD_NOW" == "$FREEZE" ]] || { echo "HEAD is $HEAD_NOW, not $FREEZE. Stop."; exit 1; }
[[ -x "$BIN" ]] || { echo "Executable not found: $BIN"; exit 1; }
DIR=$RUNS/$RUN_ID
[[ ! -e "$DIR" ]] || { echo "$DIR exists already. Use a new run_id."; exit 1; }
mkdir -p "$DIR"

ARGS=()
if [[ "$RSTEP" != "0" ]]; then
  [[ -n "$SRC_RUN" ]] || { echo "restart needs <src_run>"; exit 1; }
  RFILE=$(printf "Restart_%010d.xml" "$RSTEP")
  mkdir -p "$DIR/restart"
  cp "$RUNS/$SRC_RUN/restart/$RFILE" "$DIR/restart/"
  ARGS=(--restart_step="$RSTEP")
fi

{
  echo "run_id: $RUN_ID"; echo "mode: $MODE"; echo "restart_step: $RSTEP"; echo "restart_source: ${SRC_RUN:-none}"
  echo "date: $(date -Iseconds)"; echo "host: $(hostname)"; echo "kernel: $(uname -r)"
  echo "sphinxsys_head: $(git -C "$SRC_ROOT" rev-parse HEAD)"
  echo "git_status_tracked_changes: $(git -C "$SRC_ROOT" status --porcelain --untracked-files=no | wc -l)"
  echo "binary: $BIN"; echo "binary_mtime: $(stat -c %y "$BIN")"; echo "binary_sha256: $(sha256sum "$BIN" | cut -d' ' -f1)"
  echo "ONEAPI_DEVICE_SELECTOR: ${ONEAPI_DEVICE_SELECTOR:-unset}"
  echo "pin: ${PIN[*]:-none}"; echo "nproc_seen_by_run: $("${PIN[@]}" nproc)"
  echo "ac_online: $(cat /sys/class/power_supply/A*/online 2>/dev/null | head -1)"
  echo "power_profile: $(powerprofilesctl get 2>/dev/null || echo unknown)"
  echo "cpu_governor: $(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null || echo unknown)"
  echo "cpu_model: $(lscpu | sed -n 's/^Model name: *//p' | head -1)"
  echo "gpu: $(nvidia-smi --query-gpu=name,driver_version,pstate,power.limit,temperature.gpu --format=csv,noheader 2>/dev/null)"
  echo "icpx: $(icpx --version 2>/dev/null | head -1)"
  echo "gxx: $(g++ --version | head -1)"
  echo "--- sycl-ls (with this selector)"; sycl-ls 2>/dev/null || echo "sycl-ls not found"
} > "$DIR/meta.txt"

# 5 s sampler: threads, CPU %, GPU use, whether the process is on the GPU
cd "$DIR"
T0=$(date +%s.%N)
set +e
"${PIN[@]}" "$BIN" "${ARGS[@]}" > console.txt 2>&1 &
PID=$!
(
  echo "# epoch nlwp cpu% | gpu_util% gpu_mem_MiB gpu_temp_C sm_clock_MHz | process_on_gpu"
  while kill -0 "$PID" 2>/dev/null; do
    P=$(ps -o nlwp=,%cpu= -p "$PID" 2>/dev/null)
    G=$(nvidia-smi --query-gpu=utilization.gpu,memory.used,temperature.gpu,clocks.sm --format=csv,noheader,nounits 2>/dev/null | head -1)
    ON=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null | grep -qw "$PID" && echo yes || echo no)
    echo "$(date +%s) $P | $G | $ON"
    sleep 5
  done
) > samples.txt &
SPID=$!
wait "$PID"; RC=$?
T1=$(date +%s.%N)
kill "$SPID" 2>/dev/null; wait "$SPID" 2>/dev/null
set -e

{
  echo "exit_code: $RC"
  echo "process_wall_s: $(awk -v a="$T0" -v b="$T1" 'BEGIN{printf "%.3f", b-a}')"
  echo "max_threads_sampled: $(awk 'NR>1{print $2}' samples.txt | sort -n | tail -1)"
  echo "on_gpu_any_sample: $(grep -c '| yes$' samples.txt)"
} >> meta.txt

echo "=== $RUN_ID done (exit $RC) ==="
grep -E "Total wall time|Acoustic step time" console.txt || echo "no wall-time line: check console.txt"
tail -n 3 console.txt
exit "$RC"
