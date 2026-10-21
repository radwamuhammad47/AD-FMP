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
4. The per-finger contact force never exceeded the object's allowed grip force (40 N). Exceeding it is counted as **damage = harmful intervention**.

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
