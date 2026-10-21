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
