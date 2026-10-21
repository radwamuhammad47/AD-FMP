# AD-FMP: Active Diagnosis for Frozen Manipulation Policies

Proof of concept: can a robot running a **frozen** manipulation policy actively choose a safe
physical experiment that tells it *why* its actions stopped working (heavier object or more
slippery object), and use that evidence to choose a better correction, without retraining?

Platform: simulated **Franka Research 3 + Franka Hand** in MuJoCo 3.16 (Menagerie models,
Apache-2.0, see `assets/menagerie/ATTRIBUTION.md`). CPU only.

## Setup (reproducible)
```bash
python3 -m venv .venv                         # Python 3.12.3 used
PIP_NO_CACHE_DIR=1 .venv/bin/pip install -r requirements.lock
.venv/bin/python -m pytest -q tests           # unit + physics tests
.venv/bin/python scripts/smoke_test.py        # frozen policy under 4 conditions
.venv/bin/python scripts/record_versions.py   # writes logs/versions.json
```

## Layout
- `configs/nominal.yaml`: simulator, robot, gripper, sensor noise and the pre-registered task criteria
- `src/environment.py`: FR3 lift environment (impedance control, payload config, collision reflex, hand emulation)
- `src/base_policy.py`: frozen scripted pick-and-lift policy and its checksum
- `src/evaluation.py`: episode runner, ground-truth success criterion, Wilson intervals
- `docs/experiment_design.md`: hypotheses, ranges, methods (written before any method was run)
- `docs/related_work.md`: verified notes on ASID, RoboMD, OnlineSafeSysID, TapSampling, TeAR, 2609.22299
- `logs/`: machine inspection, physics validation, versions, experiment logs

## Results
- **Technical report:** `docs/technical_report.md` (summary, milestones, results, limitations, recommendation)
- **Videos:** `results/videos/` (replays of real test episodes; index with replay checks in `results/videos/index.csv`)
- Raw per-episode data: `results/test/*/episodes.csv`, `results/ablations/*/episodes.csv`
- Progress log and every deviation: `logs/progress.md`, `docs/experiment_design.md`

**Bottom line:** physical diagnosis plus cause-specific correction substantially improves the frozen policy
(vs fixed correction and passive diagnosis). Adaptive probe *selection* did not beat a single fixed
weighing probe on success; it only saves probes when information is not needed.

## Running heavy jobs safely
Experiments use multiprocessing. Use `--procs 12` and `OMP_NUM_THREADS=1` (as in `scripts/run_ablations.sh`).
22 workers with default BLAS threading overloaded this machine once.
