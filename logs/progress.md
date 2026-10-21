# Progress log

## 2026-10-21: Phase 0/1 + Milestone 1
- Machine: i7-13700F, 31 GiB RAM, RTX 4080 (unused), Ubuntu 24.04 RT kernel. The disk was 100% full; the pip cache was purged with user consent (+24 GB).
- Env: project venv (`.venv`, Python 3.12.3). Exact versions are in `requirements.lock` and `logs/versions.json`. No global installs. Docker was deliberately not used (no isolation gain over a project venv, larger disk cost).
- Model: Menagerie FR3 + Franka Hand. Changes are listed in the `src/environment.py` docstring.
- Issues found and fixed during bring-up, each verified:
  1. Hand servo chattered (force-limited stiff servo) → two-actuator firmware emulation.
  2. Palm hit the 10 cm block → block 6 cm tall, grasp at centre.
  3. Block ejected during slip with 32 point contacts → one flat pad per finger.
  4. NaN with heavy blocks → `mj_setConst` after runtime mass change.
  5. Soft-contact creep inflated slip thresholds 2× → `noslip_iterations=10` (creep −0.02 mm/3 s).
  6. Underdamped impedance → 4 mm grasp offset → inertia-shaped critical damping + velocity feedforward.
  7. Joint dry friction → 4 mm dead-band → frictionloss 0 (emulates FR3 torque-sensor loop).
- Physics validation: slip threshold F_slip/F_Coulomb = 0.86–0.95 over 6 (m, μ) pairs (`logs/physics_validation_raw.txt`).
- **Milestone 1 met**: 9/9 tests pass. Nominal frozen policy succeeded in 30/30 seeds (height error 0.40 mm mean, 0.60 mm max, tolerance 5 mm). Failure map of the frozen policy: `logs/frozen_policy_landscape.txt`.

## 2026-10-21: Milestone 2 (mismatch detection)
- Controller fix found via a nominal false failure: acceleration feedforward (Λ·a_des) added. Min-jerk deceleration had overshot ~7 mm, so the palm touched the block top (2/200 nominal reflexes). Tracking error is now within ±1.2 mm. Nominal frozen success: 200/200 (calibration) and 300/300 (validation).
- Monitor: rigid-grasp prediction, residuals (slip, force, track), per-50 ms nominal envelope from 200 nominal episodes, threshold at the 99th percentile ×1.05 of per-episode persistent peak score (3.25), persistence 3 steps.
- Held-out nominal false alarm: 4/300 = 1.3% [0.5, 3.4] (target was 1%; slightly above, reported as is).
- Detection: 97–100% on all changed conditions; 100% of frozen-policy failures raised an alarm. Median delay 0.16–0.26 s after lift start.
- Unnecessary alarms: "mild" condition (m 0.8–1.2, μ 0.3–0.7) alarmed on 11/11 frozen successes. These are real model mismatches, but an intervention there would be unnecessary. This is tracked as a metric.
- Alarm features: heavy → track (100%); slippery/combined → force ≈60%, slip ≈30%, track ≈9% (similar patterns, so passive H2 vs H3 is ambiguous as predicted).
- Outputs: results/monitor/{calibration.json, detection.csv, summary.json}, logs/monitor_calibration_output.txt

## 2026-10-21: Probes + observation model (toward Milestone 3)
- Design change v0.2 (before any method evaluation): reflex threshold 10 → 20 N (docs/experiment_design.md change log).
- Probe library (src/probes.py): weigh_firm, weigh_firm_heavyload, weigh_mid, relift_nominal, slip_ramp, squeeze_only (control).
  Bring-up fixes: gentle 1 s set-down from the *commanded* target (snapping to the measured pose dropped sagging heavy blocks); window-averaged features; ramp slip detection on a 50 ms moving average (single 1 mm-noise samples fired on noise).
- Observation model calibration: 10×10 (m, μ) grid × 6 seeds × 7 segments = 4200 sims (seeds 2000–2599). 0 reflexes, 0 damage events, max contact force 35.8 N.
- In-sample sanity check (optimistic, calibration data) of the MAP hypothesis after passive + one probe: passive-only H1 0.98 / H2 0.57 / H3 0.52; +weigh_firm H2/H3 0.88; +slip_ramp 0.91 overall; the control probe squeeze_only adds nothing (0.566 vs 0.562). This matches the predicted identifiability structure. Held-out evaluation pending.

## 2026-10-21: Correction layer + agents + pilot
- Success model (800 sims, seeds 7000–7799): hold boundary log(2μF/mg) > 0.04 (sharp); height error = −12.3 mm/kg·(m − L), σ 0.19 mm for clean holds.
  Design change v0.3: damage = > 40 N sustained ≥ 30 ms (single-step edge spikes during slips are not crushing).
- Corrector v1 (point estimates) failed when μ̂ was slightly overestimated (28.4 N chosen, 29.5 N needed). Corrector v2 optimises (F, L) per hypothesis under the conditional posterior (smallest F among near-ties).
- Pilot1 (dev, n = 12): B 0.42–0.58, D 0.42–1.0, C/E/E_fixedprobe/F/G 1.0 on H1–H3. Pre-registered addendum v0.4 records predictions and the fragile-object scenario before tuning.

## 2026-10-21: Main tests
- v1 test (pre-registered, seeds 5000–5199, 12,800 episodes): E_active = E_fixedprobe = G_sysid ≈ oracle on the known ranges. E_active ≫ D_passive (H2 1.00 vs 0.18) and ≫ B_fixed (H2 1.00 vs 0.035). **But** on unseen H1, E_active scored 0.48 vs 1.00 (fixed probe). M4 not met.
- v2 (prior-robust stopping, seeds 5200–5399): still 0.57 vs 1.00 on unseen H1. Diagnosis: the label-level EIG objective cannot value magnitude information inside a settled hypothesis.
- v3 (VOI objective) under dev tuning; to be tested on seeds 5400–5599 + unseen2.

## 2026-10-21: v3, fragile, ablations, crash recovery
- v3 (VOI objective, seeds 5400–5499): E_active = E_fixedprobe on every condition including unseen2 (1.00 vs 1.00), ≈1 probe per episode, ≫ D_passive.
- Fragile scenario (grip ≤ 18 N, seeds 5600–5699): no success advantage for active over the fixed probe. Diagnosis-based methods safe-stop in infeasible H3 (harm 0.00–0.02) whereas friction-blind sysID / fixed correction are harmful (0.34 / 0.35: reflexes + 8–11% damage). The EIG variant again fails on unseen2 heavy (0.02).
- PC/session crash during the first ablation attempt (22 workers, ~700 MB each, BLAS oversubscription, load 164). Orphaned workers were killed, with no results lost. Ablations re-run resumably with 12 workers, 1 BLAS thread, nice 10 (28 min total).
- Ablations (seeds 5700–5799): wrong diagnosis H2 1.00→0.03, H3 0.96→0.00. No-force: unchanged (sag carries the mass info). Adaptive = fixed stopping. EIG-only: +0.3–1.1 probes, +4 s, unseen2 0.89. Loose tolerance: all methods succeed and VOI-active stops probing (12.0 s vs 15.9 s). 3× noise: nominal false alarms 98%; the fixed probe probes 98% of them, E_active 53% (both 1.00 success).
- Metric bug found and fixed: drop_from_height counted intentional set-downs after late alarms. It now requires > 2 cm slip relative to the fingers. Noisy chunk re-run (success identical); fragile H3 spot-check unchanged.
