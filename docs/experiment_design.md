# AD-FMP experimental design (v0.1, fixed before any diagnosis method is run)

## Platform
Simulated Franka Research 3 + Franka Hand (MuJoCo 3.16, Menagerie models, see `assets/menagerie/ATTRIBUTION.md`).
The simulated robot exposes the FR3 deployment interface:
- Cartesian impedance control (K_xyz = 800 N/m) with model-based gravity compensation **including a configured payload** (`set_load`, like `franka::Robot::setLoad`).
- A collision reflex. Motion aborts if the estimated external force exceeds 20 N, where the estimate is the wrist force minus the force predicted from the configured payload, low-pass filtered with τ = 50 ms. This is like `setCollisionBehavior`.
  *Change log v0.2 (made before any method was evaluated):* 10 N → 20 N. With 10 N, an ordinary payload mismatch (1.35 kg block, 0.5 kg configured → 8.3 N) plus contact transients tripped the reflex continuously while lowering, and configuring a payload > 1 kg on a resting object tripped it immediately. Mass therefore matters mainly through the precision criterion (sag ≈ 8 mm/kg).
- Franka Hand `move(width)` / `grasp(force)`. Grasp closes at 5 cm/s, detects contact, then ramps to the commanded force (max 70 N).

## Task (frozen base policy)
Pick a 5×5×6 cm block (initial xy ±2 cm, yaw ±0.25 rad) and lift it 0.15 m. Fixed parameters: 8 N grasp force, configured load 0.5 kg, 1.5 s min-jerk lift, 2 s hold. The policy source and parameters are hashed (`policy_checksum()`), and the hash is logged with every episode.

**Success**, evaluated from simulator ground truth only:
1. The policy completes its hold phase within the episode time budget (25 s, including probes and retries).
2. Over the final 1 s of the hold, |object height − 0.15 m| ≤ 5 mm (precision lift, e.g. for hand-over or shelf placement).
3. The collision reflex is not latched at the end of the episode.
4. The per-finger contact force never exceeded the object's allowed grip force (40 N) for ≥ 30 ms. That counts as **damage = harmful intervention**; peak force is reported separately.
   *Change log v0.3 (before any method evaluation):* "never exceeded" → "not for ≥ 30 ms". Success-model calibration showed that 10% of failed (slipping) grasps produce single-step (10 ms) spikes up to 46 N when a pad slides off the block edge. Held grasps never exceeded the limit.

## Hidden physical changes
| Hypothesis | Dev / calibration range | Held-out "unseen" range |
|---|---|---|
| H4 nominal | m ∈ [0.45, 0.55] kg, μ ∈ [0.7, 0.9] | none |
| H1 heavier | m ∈ [1.2, 1.5], μ nominal | m ∈ [1.5, 1.7] |
| H2 more slippery | m nominal, μ ∈ [0.2, 0.3] | μ ∈ [0.15, 0.2] |
| H3 both | m ∈ [1.2, 1.5], μ ∈ [0.2, 0.3] | m ∈ [1.5, 1.7], μ ∈ [0.15, 0.2] |

## Physics facts that shape the study (measured, `logs/physics_validation_raw.txt`, frozen-policy map)
- Slip threshold F_slip ≈ κ·m·g/(2μ) with κ ≈ 0.93 (noslip solver on, no creep).
  → Grip-force decisions depend only on the **ratio m/μ**.
- Payload sag ≈ (m − m_cfg)·g / 800 N/m ≈ 8 mm/kg; reflex only if |m − m_cfg|·g (+ inertial) > 20 N.
  → Payload decisions depend on **m alone**.
- A failed nominal lift (slip at 8 N) reveals only a lower bound on m/μ. Passive evidence therefore **cannot** separate H1-with-slip, H2 and H3. Separating them requires a probe that holds the object, such as a firm-grip micro-lift that weighs it.

## Decision structure (why diagnosis can matter here, and where it may not)
- Correct correction for H2: raise grip only; keep load 0.5. Configuring a heavy load would over-lift by ≈ 8 mm/kg and fail the precision criterion.
- Correct correction for H1 or H3: configure load ≈ m and raise grip.
- No single fixed correction is correct for all of H1–H3, so selection value is plausible. **Whether active diagnosis beats a fixed "weigh then correct" probe is an open question** and is tested directly.

Planned ablations that *remove* decision value, where we predict diagnosis does **not** pay:
(a) a loose height tolerance (±15 mm), where the payload setting no longer matters, and (b) a correction set restricted to grip force only.

## Information boundary
The diagnosis, probe selector and corrector receive only `env.observe()`: noisy object pose (σ = 1 mm), TCP pose, gripper width, external-force estimate (σ = 0.3 N), commanded torques, and their own commands. True m and μ are available only to the evaluation code and to the oracle baseline F.

## Methods (same seeds, same initial states, same 25 s budget)
A frozen only · B fixed correction (calibrated on dev) · C random safe probes + diagnosis · D passive diagnosis (failed-attempt data only) · E active probe selection (EIG − costs) · F oracle (m, μ given) · G classical payload sysID (fixed firm-grip weigh + least-squares mass, fixed max-safe grip).

All weights, thresholds and correction rules are calibrated on dev seeds and then frozen before the test seeds are run.

## Pre-registered addendum v0.4 (written after the n=12 dev pilot, before tuning or any test run)
**Pilot observation (dev, n = 12/cell, untuned).** Once corrections are optimised under the posterior, the fixed probe (weigh_firm), the classical payload-ID baseline G (weigh → L = m̂, grip = 35 N) and active probing all reach 12/12 on H1–H3. Passive diagnosis confuses H2 and H3 (it configures a heavy payload for a light, slippery block).
**Interpretation (to be tested).** In the robust-object task the maximum safe grip (35 N) costs nothing, so knowing μ has no decision value and G is near-optimal. The only remaining advantage of active selection is skipping unnecessary probes (time).
**Prediction 1 (robust objects, max grip 35 N):** E_active ≈ E_fixedprobe ≈ G_sysid on success (difference < 5 pp). E_active uses fewer probes and less time than the fixed probe, G and C_random. E_active > D_passive on H2/H3. All diagnosis methods > B_fixed.
**Scenario 2, fragile objects (pre-registered).** Same hidden changes, but the object's known grip limit is 20 N (damage ≥ 20 N for 30 ms). Probes and corrections are restricted to ≤ 18 N, so "maximum grip" no longer covers every friction value. **Prediction 2:** here the grip decision depends on m/μ. Diagnosis that resolves m/μ (slip/weigh information) should outperform G_sysid's fixed max grip on avoiding damage/drops. Where m/μ is infeasible (F_req > 18 N), the correct action is a safe stop (abort), which is counted separately from harmful failures.
**Ablation (loose tolerance ±15 mm):** the payload setting stops mattering. Prediction: D_passive ≈ E_active and the advantage of diagnosis shrinks.

## v2 (post-hoc, written after the v1 test; evaluated only on fresh test seeds 5200–5399)
**v1 test result (primary, seeds 5000–5199).** E_active matched the fixed probe / sysID on the known ranges but scored 0.48 vs 1.00 on unseen heavy objects. Cause, from the logs: the passive force feature saturates above ~1.3 kg, so the mass posterior was prior-dominated (90% of the prior on the dev boxes). The method was confident (predicted E[S] ≈ 0.96), skipped probing, configured ~1.2 kg for 1.6–1.7 kg blocks and missed the tolerance by ~1 mm.
**Rejected fix.** A uniform prior alone lowered dev success (H2 0.70, H3 0.85), so it is not adopted.
**v2 change (no new tuned parameters).** Prior-robust stopping. A second belief with a uniform log-space prior is updated with the same observations. Probing stops only if the chosen correction's expected success is ≥ 0.9 under **both** priors. It applies to E_active and C_random (same stopping rule). Dev check: H1/H2/H3 = 1.00/1.00/0.975 (unchanged).
**Also in v2:** the oracle performs a safe stop when the required grip exceeds the limit, and the harm logging adds drop-from-height and reflex counts.
**Prediction:** v2 E_active ≈ fixed probe on unseen H1. If it still loses, the adaptive skip-probing advantage does not survive distribution shift in this task.

### v2 result (seeds 5200–5399) and diagnosis
Prediction failed. On unseen H1, E_active scored 0.57 vs 1.00 for the fixed probe / sysID (paired diff −0.43 [−0.50, −0.37], McNemar p < 1e-10). The robust check *did* engage (uniform-prior E[S] = 0.62 < 0.9). But every probe's EIG − cost was ≤ 0: EIG is measured on the hypothesis **label**, which was already settled (P(H1) ≈ 0.95), while the decision depends on the **magnitude** of the mass inside H1. **Root cause: a label-level information objective misaligned with the decision**, not uninformative probes.

## v3 (post-hoc; dev-tuned; evaluated on fresh test seeds 5400–5599 and on a new unseen set `unseen2`)
E_active with the decision-aware objective (VOI = expected gain in the best correction's success probability, minus costs), planned on the more pessimistic of the two beliefs, with prior-robust stopping. λ_time is tuned on dev seeds over the dev ranges and the old "unseen" ranges, which are now validation data for v3. `unseen2` (m 1.70–1.85, μ 0.13–0.15, mild 0.6–0.8 / 0.35–0.5) was defined before any v3 result was seen.
