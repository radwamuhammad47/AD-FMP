#!/usr/bin/env bash
# Ablations on the final robust (v3) config. Fresh test seeds 5700-5799 (offset 700, n 100).
# Resource-limited (the first attempt with 22 workers overloaded the machine) and resumable:
# each chunk saves on completion and is skipped if its episodes.csv already exists.
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
PY="nice -n 10 .venv/bin/python"
PROCS=${PROCS:-12}
CFG=configs/ablations_v3.yaml
C=dev:H4_nominal,dev:H1_heavy,dev:H2_slippery,dev:H3_both,unseen2:H1_heavy
A="--split test --seed-offset 700 --n 100 --methods-config $CFG --procs $PROCS"
run() { local out=$1; shift
  if [ -f "$out/episodes.csv" ]; then echo "skip $out (done)"; return; fi
  echo "start $out $(date +%T)"; $PY scripts/run_experiment.py $A --out "$out" "$@" && echo "done  $out $(date +%T)"; }
# 3 force vs no force, 4 wrong diagnosis (cheap methods)
run results/ablations/force_cheap --conditions $C --methods D_passive,D_passive@noforce,E_fixedprobe,E_fixedprobe@noforce,E_fixedprobe@wrongdiag
# 3 force vs no force for the active method (VOI, expensive)
run results/ablations/force_active --conditions $C --methods E_active,E_active@noforce
# 5 adaptive stopping, 9 EIG alone (no costs)
run results/ablations/stop_objective --conditions $C --methods E_active@adaptive_stop,E_active@eig_only
# 8 noisy measurements (3x tracker and wrench noise; models calibrated at nominal noise)
run results/ablations/noisy --conditions $C --env-override sensors.object_pos_noise=0.003 sensors.wrench_noise=0.9 \
  --methods D_passive,E_fixedprobe,E_active,G_sysid
# loose height tolerance (15 mm): payload setting no longer decision-relevant
run results/ablations/loose_tol --conditions $C --env-override task.height_tolerance=0.015 --override "common.sm_override={tol: 0.015}" \
  --methods B_fixed,D_passive,E_fixedprobe,E_active
echo ABLATIONS_DONE
