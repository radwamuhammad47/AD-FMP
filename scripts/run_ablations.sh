#!/usr/bin/env bash
# Ablations on the final robust (v3) config. Fresh test seeds 5700-5799 (offset 700, n 100).
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
CFG=configs/ablations_v3.yaml
C=dev:H4_nominal,dev:H1_heavy,dev:H2_slippery,dev:H3_both,unseen2:H1_heavy
A="--split test --seed-offset 700 --n 100 --methods-config $CFG"
# 3: force vs no force (+ base methods on the same seeds); 4: wrong diagnosis; 5: adaptive stop; 9: EIG-only
$PY scripts/run_experiment.py $A --conditions $C --out results/ablations/main \
  --methods D_passive,D_passive@noforce,E_fixedprobe,E_fixedprobe@noforce,E_fixedprobe@wrongdiag,E_active,E_active@noforce,E_active@adaptive_stop,E_active@eig_only
# 8: noisy measurements (3x tracker and wrench noise at test time; models calibrated at nominal noise)
$PY scripts/run_experiment.py $A --conditions $C --out results/ablations/noisy \
  --env-override sensors.object_pos_noise=0.003 sensors.wrench_noise=0.9 \
  --methods D_passive,E_fixedprobe,E_active,G_sysid
# loose height tolerance (15 mm): payload no longer decision-relevant
$PY scripts/run_experiment.py $A --conditions $C --out results/ablations/loose_tol \
  --env-override task.height_tolerance=0.015 --override "common.sm_override={tol: 0.015}" \
  --methods B_fixed,D_passive,E_fixedprobe,E_active
echo ABLATIONS_DONE
