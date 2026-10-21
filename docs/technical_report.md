# AD-FMP: Active Diagnosis for Frozen Manipulation Policies — Technical Report

*Proof of concept in simulation (Franka FR3 + Franka Hand, MuJoCo 3.16). 2026-10-21. All numbers below come from files under `results/`. Every claim names its source run.*

## 1. Summary

**Question.** Can a robot whose manipulation policy is frozen diagnose *why* its actions stopped working (heavier object, more slippery object, or both) by choosing a safe physical experiment, and use the evidence to act better, without retraining?

**Answer from this proof of concept.**

1. **Acting on physical evidence works.** Detection, then diagnosis, then a cause-specific correction turns a frozen policy that fails 93–100% of the time under change into one that succeeds 0.93–1.00 on the known ranges. It beats a fixed correction (H2 slippery: 1.00 vs 0.035) and passive diagnosis from the failed attempt (H2: 1.00 vs 0.18), with paired McNemar p < 1e-10, n = 200 (v1 test, §5.1). Acting on the *wrong* diagnosis drops success to 0.00–0.03 (ablation, §5.5). The diagnosis demonstrably changes and improves the decision.
2. **Actively *choosing* the experiment did not beat a single well-chosen fixed probe on task success**, in any test we ran: 3 robust-object test sets, a fragile-object scenario, and 6 ablations. The pre-registered active method (v1, label-level information gain) was *worse* on unseen heavy objects (0.48 vs 1.00). A decision-aware version (v3, value of information) matches the fixed probe exactly (1.00 vs 1.00 on a newly defined unseen set). **Milestone 4 is not met.**
3. **Where active selection does help, the gain is in probing effort only.** In the cases where the information isn't needed, the v3 method probes about 0–53% of the time while the fixed probe probes about 98–100%, at equal success: when the task tolerance makes the payload irrelevant, and when noisy sensing produces false alarms (§5.5).
4. **Diagnosis prevents harm when the task is infeasible.** With a 20 N fragile-object grip limit, the Bayesian methods recognize that no allowed grip will hold and stop safely (harm 0.00–0.02). The friction-blind payload-ID baseline and the fixed correction cause reflexes or damage in 34–35% of those episodes (§5.4).

**Recommendation (§8):** proceed to a *limited* physical FR3 pilot of the diagnose-then-correct pipeline, using a fixed weighing probe gated by value of information. Do **not** yet claim, or invest in, adaptive probe selection as the contribution. In this task one probe resolves everything that matters, so the next simulation study must use a task with several decision-relevant unknowns that require *different* probes.

## 2. Setup

| Item | Choice |
|---|---|
| Robot | FR3 arm + Franka Hand from MuJoCo Menagerie (commit `bf75643`, Apache-2.0, `assets/menagerie/ATTRIBUTION.md`). 7 bring-up fixes are documented in `logs/progress.md` (hand firmware emulation, contact pads, creep removal via noslip, inertia-shaped damping, velocity and acceleration feedforward, joint friction). |
| Robot interface emulated | Cartesian impedance (800 N/m), gravity compensation including a **configured payload** (`setLoad`), a collision reflex at 20 N on the estimated external force, and Franka Hand `grasp(force)` up to 70 N |
| Task | Pick a 5×5×6 cm block (random pose) and lift it 15 cm. Success: final-second height error ≤ 5 mm, no reflex latched, no damage (> 40 N for ≥ 30 ms), within 25 s including probes and retries |
| Frozen policy | Scripted pick-and-lift: 8 N grip, 0.5 kg load, min-jerk lift. Checksum `c154ea759a56d953`, identical in every logged episode |
| Hidden changes | H1 mass 1.2–1.5 kg, H2 friction 0.2–0.3, H3 both, H4 nominal (0.45–0.55 kg, μ 0.7–0.9). Unseen: mass 1.5–1.7, μ 0.15–0.2, combined, mild. `unseen2` (defined later, §6): mass 1.70–1.85, μ 0.13–0.15, mild 0.6–0.8 / 0.35–0.5 |
| Physics validation | Slip threshold matches Coulomb F = mg/(2μ) within 0.86–0.95 over 6 (m, μ) pairs, with zero creep (`logs/physics_validation_raw.txt`) |
| Information boundary | Agents see only noisy observations: object pose σ 1 mm, external force σ 0.3 N, TCP pose, gripper width, their own commands. True (m, μ) are used only by evaluation and the oracle |

### Pipeline
1. **Outcome monitor** (`src/outcome_monitor.py`): rigid-grasp prediction with slip, force and tracking residuals, z-scored against a 50 ms nominal envelope fitted on 200 nominal episodes.
2. **Diagnosis** (`src/diagnosis.py`): Bayesian posterior on a 40×40 log-(m, μ) grid, with hypotheses H1–H4 as regions of the grid. The observation model is calibrated on a 10×10 grid × 6 seeds × 7 segments (4,200 sims, Student-t likelihood, temperature 2 chosen by dev Brier score).
3. **Probe library** (`src/probes.py`): six safe micro-experiments (≤ 1.5 cm lift, grip ≤ 30 N, or ≤ 18 N for fragile objects): firm weigh, weigh with heavy load, mid-grip weigh, nominal relift, grip ramp-down to slip, and a squeeze-only *control* probe.
4. **Probe selector** (`src/probe_selector.py`): v1/v2 score = EIG over H − λ·(time, risk, disruption). v3 score = value of information (VOI) = expected gain in the best correction's success probability, minus costs.
5. **Corrector** (`src/action_corrector.py`): external wrapper that overrides only the grip force and payload. One cause-specific correction per hypothesis is optimized for expected success under that hypothesis's posterior, and the one with the highest full-posterior expected success is chosen, or a **safe stop** if none exceeds 0.1. The success model is calibrated on 800 simulations.

### Methods (same seeds, initial states and 25 s budget)
A frozen only · B fixed correction (dev-tuned: 35 N, 1.35 kg) · C random probes · D passive (failed-attempt evidence only) · E active · E-fixed (one fixed probe, dev-tuned: `weigh_firm`) · F oracle (true m, μ given to the same rule) · G classical payload sysID (weigh, then L = m̂ by least squares, maximum safe grip).

### Protocol
Calibration, dev and test seeds are disjoint (`configs/experiments.yaml`). All weights and thresholds were tuned on dev and frozen with checksums (`results/frozen/`) before each test. Every test set was used once. The pre-registration and every later change are in `docs/experiment_design.md` with timestamps relative to the results.

## 3. Milestones

| Milestone | Status | Evidence |
|---|---|---|
| M1 environment works | **Met** | 14/14 tests pass. Nominal frozen success 300/300 (validation), height error 0.4 mm mean |
| M2 changes detectable | **Met** | All 1,372 v1-test episodes in which the frozen policy failed raised an alarm (100%). Nominal false alarm 0/200 (v1 test) and 1/200 (v2); 1.3% [0.5, 3.4] on held-out monitor validation (target 1%) |
| M3 diagnosis meaningful | **Met, with the identifiability limit made explicit** | Passive evidence identifies H1 (0.995) but not H2 vs H3: accuracy 0.12 on H2 with a wrongly confident H3 (ECE 0.51). After one probe: 0.995–1.00, ECE 0.01–0.04 (v1 test, `diagnosis_quality.csv`) |
| M4 active probing adds value | **Not met** | Active ≤ fixed probe on success in every test. The v1 pre-registered method was worse under shift (0.48 vs 1.00) |
| M5 evidence improves behavior | **Met** | E and E-fixed ≫ A, B, D on held-out and unseen conditions, with CIs (§5) |
| M6 second family | **Partially** | Fragile-object constraint scenario only (§5.4). No new physical-change family or task (see §7) |

## 4. Physics structure that explains the results

- Holding needs **2μF ≥ m·g** (Coulomb, validated), so the grip decision depends on **m/μ**.
- With impedance control, sag ≈ 12 mm/kg × (m − configured load), so the payload decision depends on **m alone**.
- A failed nominal lift (slip) reveals only m/μ, which is why passive evidence confuses H2 with H3. One firm-grip micro-lift measures m directly (when held, the wrist force reads (m − L)·g; e.g. 8.41 N measured vs 8.34 N predicted). From m and the slip evidence, μ follows.
- **Consequence:** one weighing probe resolves everything decision-relevant in this task. There is no situation where a *different* probe is needed, which leaves adaptive selection nothing to choose between except "probe" and "don't probe".

## 5. Results

### 5.1 Main robust-object test, v1, pre-registered (seeds 5000–5199, n = 200 per cell, 12,800 episodes)

![v1](figures/fig1_main_v1.png)

| condition | A | B | C | D | **E** | E-fixed | F | G |
|---|---|---|---|---|---|---|---|---|
| H4 nominal | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| H1 heavy | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| H2 slippery | 0.04 | 0.035 | 0.97 | 0.18 | **1.00** | 1.00 | 1.00 | 1.00 |
| H3 both | 0.00 | 0.94 | 0.93 | 0.87 | 0.93 | 0.93 | 0.94 | 0.93 |
| unseen H1 | 0.00 | 1.00 | 0.475 | 0.455 | **0.48** | 1.00 | 1.00 | 1.00 |
| unseen H2 | 0.00 | 0.00 | 0.97 | 0.47 | 0.915 | 1.00 | 1.00 | 1.00 |
| unseen H3 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| unseen mild | 0.10 | 0.68 | 0.99 | 0.99 | 0.98 | 1.00 | 1.00 | 1.00 |

- E vs D on H2: +0.82 [0.77, 0.88]. E vs B on H2: +0.97. Both p < 1e-10 (exact McNemar, paired seeds).
- **E vs E-fixed on unseen H1: −0.52 [−0.59, −0.45]** (104 vs 0 discordant pairs).
- Unseen H3 needs 37–55 N of grip, above the 35 N correction ceiling, so it is infeasible for every method including the oracle.
- Full tables: `results/test/main_robust/report.md`.

### 5.2 Failure analysis and revisions (post-hoc, each evaluated on fresh test seeds)

![versions](figures/fig2_unseen_heavy_versions.png)

- **v1 → v2.** First hypothesis: the mass posterior was prior-dominated, because the passive force feature saturates above ~1.3 kg and 90% of the prior sits on the dev boxes. Fix: prior-robust stopping, i.e. stop only if expected success ≥ 0.9 under both the box prior and a uniform prior. **Result on seeds 5200–5399: still 0.57 vs 1.00. The prediction failed.**
- **v2 diagnosis (replay of logged episodes).** The robust check *did* engage (uniform-prior E[S] = 0.62). But every probe's EIG − cost was ≤ 0, because EIG is measured on the hypothesis **label**, which was already settled (P(H1) = 0.95), while the decision needed the **magnitude** of the mass.
- **Root cause: a label-level information objective that is misaligned with the decision.**
- **v3.** VOI objective, λ_time tuned on dev (0.005). Seeds 5400–5499 plus a new `unseen2` set defined before any v3 result: E = E-fixed = 1.00 on unseen and unseen2 heavy, and ≫ D (+0.61 to +1.00). But it now probes about once per episode everywhere, so it *is* the fixed probe in effect. Raising λ_time makes it skip necessary probes first (dev H2 drops to 0.85 at λ = 0.04, `logs/tuning_voi.txt`).
- **Interpretation.** The time savings of v1 came from overconfidence. Once uncertainty about the decision is accounted for correctly, the optimal policy in this task *is* "weigh once".

### 5.3 Diagnosis quality (v1 test, after the decision)

| | H1 | H2 | H3 | unseen H2 |
|---|---|---|---|---|
| D passive: accuracy / ECE | 0.995 / 0.07 | **0.12 / 0.51** | 0.92 / 0.31 | 0.44 / 0.17 |
| E active: accuracy / ECE | 1.00 / 0.05 | 0.995 / 0.01 | 1.00 / 0.02 | 0.915 / 0.07 |
| E-fixed: mass error (kg) | 0.03 | 0.02 | 0.05 | 0.02 |

When evidence is ambiguous, passive diagnosis is overconfident *and* wrong, the case Milestone 3 warns about. Mass error on unseen heavy objects without probing: 0.28–0.30 kg (D, v1 E). With a probe: 0.10 kg.

### 5.4 Fragile objects: grip limit 20 N, probes and corrections ≤ 18 N (seeds 5600–5699, n = 100, 7,200 episodes)

![fragile](figures/fig3_fragile_infeasible.png)

- H1, H2 and mild: all diagnosis methods 0.96–1.00. B: 0.23 on H1.
- E (VOI) is about 2 s faster than E-fixed on H2 (13.2 s vs 15.4 s), because passive slip evidence often suffices. Its *label* accuracy there is only 0.48 while its success is 1.00: when the remaining ambiguity doesn't change the decision, it acts without resolving it.
- H3 (infeasible): every method fails the task, but the outcomes differ. G and B are harmful in 34–35% of episodes (collision reflexes, 8–11% damage); the diagnosis-based methods stop safely (E-fixed and oracle 1.00 safe stops, harm 0.00; E 0.02).
- Borderline friction (unseen2 slippery, needs 16–19 N): the oracle stops safely in 100% of these (success 0.00) because the success model is conservative at the friction limit, while "try anyway" succeeds 0.56. This is a calibration limitation (§7).
- The EIG variant again fails on unseen2 heavy (0.02), replicating the §5.2 mechanism in a second scenario.

### 5.5 Ablations (final v3 config, seeds 5700–5799, n = 100 per cell)

![adaptivity](figures/fig4_probe_adaptivity.png)

| # | Ablation | Result |
|---|---|---|
| 1, 2 | active vs random / passive | §5.1–5.2: random reaches similar success with 1.4–3.0 probes; passive fails H2/H3 and unseen cases |
| 3 | with vs without force/torque signals | Unchanged (E 1.00/1.00/0.96/1.00). Detection without force: 1.0% false alarms. Impedance-control sag carries the mass information |
| 4 | correct vs incorrect diagnosis | Acting on the runner-up hypothesis: H2 1.00 → **0.03**, H3 0.96 → **0.00** |
| 5 | fixed vs adaptive stopping | Identical |
| 6 | single vs combined changes | Combined (H3) is the hardest feasible case: 0.91–0.96 for every diagnosis method; oracle 0.94 in v1 (0.78 in v3, where its conservative success model safe-stops near the grip limit) |
| 7 | known vs unseen ranges | Fixed probe robust (1.00). v1 active fails (§5.2). v3 robust |
| 8 | 3× sensor noise | Nominal false alarms 98%. E-fixed probes in 98% of them, E in 53%, both 1.00 success. Passive collapses (nominal 0.80, H3 0.53) |
| 9 | EIG alone vs cost-adjusted vs VOI | EIG with no costs: +0.3–1.1 probes, +4 s, unseen2 heavy 0.89. Cost-adjusted EIG fails under shift (§5.2). VOI is robust |
| – | loose tolerance (15 mm) | Every method succeeds, including B and D (the payload no longer matters). VOI-active stops probing (0–0.04 probes, 12.0 s vs 15.9 s) |

### 5.6 Cost and safety
- Probes add about 3.9–5.3 s per probe and at most 1.5 cm of displacement. Peak probe contact force: 35.8 N (robust) and 21.3 N transient (fragile).
- No damage events occurred in any calibration probe.
- Unnecessary interventions under nominal conditions equal the false-alarm rate (0–0.5%) at standard noise; under 3× noise they are 53% (E) vs 98% (E-fixed, G).

## 6. Deviations and corrections (complete list)

All are recorded in `docs/experiment_design.md` / `logs/progress.md`.
- Reflex threshold 10 → 20 N (v0.2); damage requires ≥ 30 ms (v0.3). Both before any method was evaluated.
- v2 and v3 are post-hoc revisions, each tested on fresh seeds. The "unseen" ranges became validation data for v3, so `unseen2` was defined before any v3 result was seen.
- E in the fragile scenario reused the robust dev tuning, while B and E-fixed were re-tuned. That favors the baselines, if anything.
- Metric bug: "drop from height" counted intentional set-downs after late alarms. It was fixed to require > 2 cm slip relative to the fingers. The affected run was re-executed: success was identical, the harm artifact disappeared, and the fragile spot-check was unchanged.
- The first ablation attempt overloaded the PC (22 workers, BLAS oversubscription) and was killed with no results. It was re-run with 12 workers and 1 BLAS thread.
- The oracle in v1 clipped infeasible grips; from v2 on it stops safely.

## 7. Limitations

- **Simulation only.** The observation model is calibrated on the *same simulator* it is evaluated in, so model mismatch is tested only through sensor noise and range shift. Real FR3 joint-torque-based wrench estimates, friction variability, block deformation and tracker latency are not modeled.
- **One task, one geometry.** A single block size and grasp, with low-dimensional state. No vision-language-action or learned policy. The "frozen policy" is a scripted controller.
- **M6 not done.** Fragile objects change the *constraint*, not the physical-change family. A real second family (e.g. center-of-mass offset, actuator force degradation as in TeAR, or a pushing task) is still needed.
- **Calibration limits.** The success model's hold boundary is sharp and conservative near the friction limit (oracle 0.00 vs 0.56 on borderline cases), and its middle probability bins are miscalibrated, based on few cases (n = 11–16 per bin).
- **Ceiling effects.** Many cells are at 1.00, so the tests can show equivalence (CI width ≤ 0.03) but not small advantages.
- **Compute.** Deliberation time is not charged to the episode (VOI takes about 1–3 s of CPU per decision).

## 8. Related work and novelty (verified, see `docs/related_work.md`)

- **2609.22299 (When Does Test-Time Physical Diagnosis Pay?)** is the closest work. Its "evidence use" failure appears here concretely: the v1/v2 selector bought information it could not use for the decision.
  - Its "decision value" and "selection value" conditions predict our results. A fixed correction fails (selection value present), but a *fixed probe* already captures all of the decision value, so the value of *choosing* probes is about zero in this task.
  - Our contribution is a concrete manipulation instance with an explicit, auditable belief-to-correction layer, and the identification of the label-vs-decision objective mismatch as a specific failure mechanism.
- **ASID** (Fisher-information exploration) and **OnlineSafeSysID** (safe payload ID) correspond to our sysID baseline G. In robust-object conditions a classical weighing step is as good as everything else; it fails only when the friction/grip constraint binds (fragile scenario).
- **TeAR** (learned telemetry-based action rectification) and **RoboMD** (offline vulnerability discovery) address different settings: passive and learned, and pre-deployment, respectively.

## 9. Recommendation on physical-robot experiments

**Proceed with a limited FR3 pilot, scoped to what the evidence supports:**
1. Port the diagnose-then-correct pipeline with **one fixed weighing probe, gated by VOI** (skip it when the decision can't change). Use the real FR3 external-wrench estimate and `setLoad`.
2. **Recalibrate the observation and success models on the robot**: a 4×4 grid of weighted blocks × friction sleeves, about 3 trials each. Check the calibration (ECE) before evaluating corrections.
3. **Safety:** keep the 1.5 cm probe envelope, gentle 1 s set-downs from the commanded target, collision thresholds of 20 N or more, and safe stop when no correction is expected to succeed.

**Do not claim, or build a physical study around, adaptive probe selection yet.** The simulation evidence says it pays only through probing economy. Before the robot, design a simulation task with **several decision-relevant unknowns that need different probes** (e.g. mass, friction and center-of-mass offset, or friction plus actuator degradation), where a single fixed probe cannot resolve everything. That is the setting in which the central hypothesis could actually be confirmed.

## 10. Reproduction and artifacts

```bash
python3 -m venv .venv && PIP_NO_CACHE_DIR=1 .venv/bin/pip install -r requirements.lock
.venv/bin/python -m pytest -q tests                      # 14 tests
.venv/bin/python scripts/smoke_test.py
.venv/bin/python scripts/calibrate_monitor.py            # monitor (+ "slip,track" for no-force)
.venv/bin/python scripts/calibrate_obs_model.py          # 4,200 sims (+ --segments for fragile probes)
.venv/bin/python scripts/calibrate_success_model.py
# tests: see logs/commands.log for the exact commands; frozen configs in results/frozen/
scripts/run_ablations.sh                                  # resumable, 12 workers
.venv/bin/python scripts/analyze_results.py results/test/main_robust
.venv/bin/python scripts/make_report_figures.py
MUJOCO_GL=egl .venv/bin/python scripts/render_videos.py --scenario robust_v3   # and --scenario fragile
```

- **Raw per-episode data:** `results/**/episodes.csv` (all episodes; nothing filtered), with belief histories and events in `details.jsonl`.
- **Summaries:** `summary.csv`, `paired_tests.csv`, `diagnosis_quality.csv`, `report.md`.
- **Versions:** `requirements.lock`, `logs/versions.json`.

### Simulation videos (`results/videos/`, replays of real test episodes; 28/28 logged replays reproduce the recorded outcome)

| Scenario | Case | Comparison (2×2: frozen / passive / active / sysID) | What to watch |
|---|---|---|---|
| robust | nominal | `robust_v3/dev_H4_nominal__comparison__seed5400.mp4` | No alarm, so no intervention |
| robust | heavy | `robust_v3/dev_H1_heavy__comparison__seed5400.mp4` | Frozen policy sags below tolerance; payload configured after diagnosis |
| robust | slippery | `robust_v3/dev_H2_slippery__comparison__seed5400.mp4` | Passive belief favors "both"; the weighing probe flips it to "slippery" and the correction succeeds |
| robust | both | `robust_v3/dev_H3_both__comparison__seed5400.mp4` | Payload and grip corrected together |
| robust | unseen heavy | `robust_v3/unseen2_H1_heavy__comparison__seed5400.mp4` | Passive fails; probing methods succeed |
| fragile | slippery | `fragile/dev_H2_slippery__comparison__seed5600.mp4` | Grip raised within the 18 N limit |
| fragile | both (infeasible) | `fragile/dev_H3_both__comparison__seed5600.mp4` (+ `dev_H3_both__E_fixedprobe__seed5600.mp4`) | Friction-blind sysID trips the collision reflex (harmful); active diagnosis retries and fails harmlessly; the fixed-probe method recognizes infeasibility and **stops safely** |
| fragile | mild | `fragile/unseen_mild__comparison__seed5602.mp4` | Moderate changes corrected |

Single-method videos for each cell are named `<condition>__<method>__seed<k>.mp4`. The full list, with replay-vs-log checks, is in `results/videos/index.csv`.
