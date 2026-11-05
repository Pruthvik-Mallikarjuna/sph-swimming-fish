#!/usr/bin/env bash
# Restart every continuous run (R1_g1..10, R2_c1..10) from step 1000; archive to USB; prune fluid VTPs.
R=$HOME/Desktop/ThesisReport/scripts/runs/run_sycl_case.sh
DEST=/media/pruthvik/0F70-8396/thesis_runs_SPHinXsys_1612330e4
T=$HOME/thesis_runs
cd $HOME/Desktop/ThesisReport
for i in 1 2 3 4 5 6 7 8 9 10; do
  for dev in g c; do
    src=R1_g$i; mode=gpu; [ $dev = c ] && src=R2_c$i && mode=cpu
    id=R3_${dev}${i}_rs1000
    [ -e $T/$id ] && { echo "skip $id (exists)"; continue; }
    $R $id $mode 1000 $src || { echo "FAILED $id"; continue; }
    python3 scripts/ch6_extract.py $T/$id
    tar cf $DEST/$id.tar -C $T $id && tar -df $DEST/$id.tar -C $T >/dev/null 2>&1 && echo "USB OK $id" || { echo "USB DIFF $id, VTPs kept"; continue; }
    [ $id != R3_g9_rs1000 ] && [ $id != R3_c7_rs1000 ] && rm -f $T/$id/output/WaterBody_*.vtp
    sleep 60
  done
done
echo "=== RESTARTS DONE $(date) ==="
