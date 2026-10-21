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
