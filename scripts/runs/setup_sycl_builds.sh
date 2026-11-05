#!/usr/bin/env bash
# Put ~/sphinxsys on the frozen commit and build the SYCL fish case twice: build_sycl (icpx, float) and build (g++, double).
# Logs go to $RUNS/_setup/. Run it once; it stops at the first problem.
set -euo pipefail
SRC_ROOT=${SRC_ROOT:-$HOME/sphinxsys}
RUNS=${RUNS:-$HOME/thesis_runs}
JOBS=${JOBS:-3}
FREEZE=1612330e4
LOG=$RUNS/_setup
mkdir -p "$LOG"

cd "$SRC_ROOT"
# Uncommitted changes to tracked files would change the frozen code.
if [[ -n "$(git status --porcelain --untracked-files=no)" ]]; then
  echo "Tracked files have local changes. Commit or stash them first:"; git status --short --untracked-files=no; exit 1
fi
git log -1 --oneline > "$LOG/head_before.txt"
git fetch origin
git checkout --detach "$FREEZE"
git rev-parse HEAD | tee "$LOG/head_after.txt"

# Re-run configure so the log shows target and precision.
command -v icpx >/dev/null || { echo "icpx not found: run  source /opt/intel/oneapi/setvars.sh  first"; exit 1; }
cd "$SRC_ROOT/build_sycl"
cmake . 2>&1 | tee "$LOG/configure_sycl.txt"
grep -E "Float is used|SPHinXsysSYCL target" "$LOG/configure_sycl.txt" || { echo "No float/target line in configure log"; exit 1; }
grep -E "^(CMAKE_BUILD_TYPE|CMAKE_CXX_COMPILER|SPHINXSYS_USE_SYCL|SPHINXSYS_SYCL_TARGETS|SPHINXSYS_USE_FLOAT)[:=]" CMakeCache.txt \
  | tee "$LOG/cache_sycl.txt"
cmake --build . --target test_2d_flow_stream_around_fish_sycl -j"$JOBS" 2>&1 | tee "$LOG/build_sycl.txt" | tail -3

# Same case source, double, host execution.
cd "$SRC_ROOT/build"
cmake . 2>&1 | tee "$LOG/configure_host.txt" | tail -3
grep -E "^(CMAKE_BUILD_TYPE|CMAKE_CXX_COMPILER|SPHINXSYS_USE_SYCL|SPHINXSYS_USE_FLOAT)[:=]" CMakeCache.txt \
  | tee "$LOG/cache_host.txt"
cmake --build . --target test_2d_flow_stream_around_fish_sycl -j"$JOBS" 2>&1 | tee "$LOG/build_host.txt" | tail -3

echo "=== builds done. Check: cache_sycl.txt (USE_SYCL ON, targets incl. spir64, Release),"
echo "    cache_host.txt (USE_SYCL OFF, USE_FLOAT OFF, Release) ==="
cat "$LOG/cache_sycl.txt" "$LOG/cache_host.txt"
