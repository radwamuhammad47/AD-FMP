"""Render simulation videos of real (deterministically replayed) test episodes.

For each case (scenario, condition, seed) and method, the episode is re-run with the frozen
config used in the test. The replayed outcome is checked against episodes.csv, and frames are
captured at 25 fps (real time) and encoded with ffmpeg.

Outputs (results/videos/):
  <scenario>/<condition>__<method>__seed<k>.mp4    close-up + wide view with overlays
  <scenario>/<condition>__comparison__seed<k>.mp4  2x2 grid of methods (close-up views)
  index.csv                                         case list with replayed vs logged outcome

usage: MUJOCO_GL=egl render_videos.py [--scenario robust_v3|fragile] [--methods ...]
"""
import argparse, os, subprocess, sys
os.environ.setdefault("MUJOCO_GL", "egl")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mujoco
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

import run_experiment as rx
from src.base_policy import apply_action
from src.conditions import load_experiments, sample_condition
from src.environment import FR3LiftEnv

EXP = load_experiments()
SCEN = {
    "robust_v3": {"cfg": "results/frozen/methods_robust_v3.yaml", "env": [], "csv": "results/test/main_robust_v3/episodes.csv",
                  "conditions": ["dev:H4_nominal", "dev:H1_heavy", "dev:H2_slippery", "dev:H3_both", "unseen2:H1_heavy"],
                  "methods": ["A_frozen", "D_passive", "E_active", "G_sysid"]},
    "fragile": {"cfg": "results/frozen/methods_fragile.yaml", "env": ["block.max_grip_force=20"], "csv": "results/test/fragile/episodes.csv",
                "conditions": ["dev:H2_slippery", "dev:H3_both", "unseen:mild"],
                "methods": ["A_frozen", "D_passive", "E_active", "G_sysid"]},
}
FPS, W, H = 25, 640, 480
try:
    FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    FONT_B = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
except OSError:
    FONT = FONT_B = ImageFont.load_default()


def cameras():
    close = mujoco.MjvCamera(); close.lookat[:] = [0.5, 0.0, 0.07]; close.distance, close.azimuth, close.elevation = 0.65, 90, -12
    wide = mujoco.MjvCamera(); wide.lookat[:] = [0.35, 0.0, 0.25]; wide.distance, wide.azimuth, wide.elevation = 1.5, 135, -22
    return close, wide


def status(agent, obs, a):
    s = {"phase": a.phase, "lines": []}
    st = getattr(agent, "state", "attempt")
    s["state"] = st
    if getattr(agent, "monitor", None) is not None and agent.monitor.alarm:
        s["lines"].append(f"ALARM at t={agent.monitor.alarm_t:.2f}s (mismatch detected)")
    if getattr(agent, "probes_run", None):
        s["lines"].append("probes: " + ", ".join(agent.probes_run))
    if getattr(agent, "correction", None) is not None:
        c = agent.correction
        s["lines"].append(f"correction [{c.label}]: grip {c.grip_force:.0f} N, payload {c.load:.2f} kg")
    if st == "aborted":
        s["lines"].append("SAFE STOP: no correction expected to succeed")
    s["belief"] = agent.belief.hyp_probs() if getattr(agent, "belief", None) is not None else None
    return s


def overlay(img, title, sub, s, t, final=None):
    im = Image.fromarray(img); d = ImageDraw.Draw(im, "RGBA")
    d.rectangle([0, 0, im.width, 62], fill=(0, 0, 0, 150))
    d.text((8, 4), title, font=FONT_B, fill=(255, 255, 255))
    d.text((8, 26), sub, font=FONT, fill=(220, 220, 220))
    d.text((8, 44), f"t = {t:5.2f} s   state: {s['state']}   phase: {s['phase']}", font=FONT, fill=(255, 230, 120))
    y = 70
    for ln in s["lines"]:
        d.rectangle([4, y - 2, 8 + 8.2 * len(ln), y + 17], fill=(0, 0, 0, 120))
        d.text((8, y), ln, font=FONT, fill=(255, 255, 255)); y += 21
    if s["belief"]:
        x0, y0 = im.width - 210, 70
        d.rectangle([x0 - 6, y0 - 4, im.width - 4, y0 + 100], fill=(0, 0, 0, 140))
        d.text((x0, y0 - 2), "belief  P(cause | evidence)", font=FONT, fill=(255, 255, 255))
        names = {"H1": "H1 heavier", "H2": "H2 slipperier", "H3": "H3 both", "H4": "H4 nominal"}
        for i, h in enumerate(["H1", "H2", "H3", "H4"]):
            p = s["belief"][h]; yy = y0 + 20 + 19 * i
            d.text((x0, yy), names[h], font=FONT, fill=(230, 230, 230))
            d.rectangle([x0 + 110, yy + 3, x0 + 110 + 55 * p, yy + 14], fill=(90, 170, 255, 230))
            d.text((x0 + 170, yy), f"{p:.2f}", font=FONT, fill=(255, 255, 255))
    if final is not None:
        ok, mode = final[:2]
        aborted = len(final) > 2 and final[2]
        txt = "SUCCESS" if ok else ("SAFE STOP: task infeasible, object left unharmed" if aborted else f"FAILURE ({mode})")
        col = (40, 200, 90, 220) if ok else ((230, 160, 20, 230) if aborted else (220, 60, 60, 220))
        d.rectangle([0, im.height - 44, im.width, im.height], fill=col)
        d.text((12, im.height - 36), txt, font=FONT_B, fill=(255, 255, 255))
    return np.asarray(im)


def encode(frames, path):
    h, w = frames[0].shape[:2]
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23", path],
                         stdin=subprocess.PIPE)
    for f in frames:
        p.stdin.write(np.ascontiguousarray(f).tobytes())
    p.stdin.close(); p.wait()


def run_and_capture(method, cond, seed, renderer, cams):
    grp, name = cond.split(":")
    rg = EXP["conditions"][grp][name]
    env = FR3LiftEnv(rx.G_["cfg"])
    m, mu = sample_condition(rg, seed)
    ag = rx.make_agent(method, env, {"mass": m, "friction": mu}, seed)
    obs = env.reset(m, mu, np.random.default_rng(seed)); ag.reset(obs)
    title = f"{method}   |   {cond}"
    sub = f"hidden (evaluation only): mass {m:.2f} kg, friction {mu:.2f}   seed {seed}"
    every = int(round(1 / (FPS * env.ctrl_dt)))
    close_frames, wide_frames, k, s = [], [], 0, None
    while not ag.done and env.t < env.cfg["task"]["time_budget"]:
        a = ag.act(obs); apply_action(env, a); env.step(); obs = env.observe()
        if k % every == 0:
            s = status(ag, obs, a)
            bz = float(env.data.qpos[env.block_qadr + 2])
            cams[0].lookat[:] = [env.data.qpos[env.block_qadr], env.data.qpos[env.block_qadr + 1], min(max(bz + 0.03, 0.08), 0.24)]
            imgs = []
            for cam in cams:
                renderer.update_scene(env.data, camera=cam); imgs.append(renderer.render().copy())
            close_frames.append((imgs[0], s, env.t)); wide_frames.append(imgs[1])
        k += 1
    # final frame after the episode ends (captures e.g. a safe stop decided on the last step)
    s = status(ag, obs, a)
    imgs = []
    for cam in cams:
        renderer.update_scene(env.data, camera=cam); imgs.append(renderer.render().copy())
    close_frames.append((imgs[0], s, env.t)); wide_frames.append(imgs[1])
    return close_frames, wide_frames, title, sub, (m, mu)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default="robust_v3", choices=list(SCEN))
    ap.add_argument("--methods", default=None)
    ap.add_argument("--conditions", default=None)
    a = ap.parse_args()
    sc = SCEN[a.scenario]
    methods = a.methods.split(",") if a.methods else sc["methods"]
    conds = a.conditions.split(",") if a.conditions else sc["conditions"]
    rx.setup(sc["cfg"], [], sc["env"])
    log = pd.read_csv(sc["csv"])
    out = f"results/videos/{a.scenario}"; os.makedirs(out, exist_ok=True)
    rmodel = FR3LiftEnv(rx.G_["cfg"]).model
    rmodel.vis.headlight.ambient[:] = [0.45, 0.45, 0.45]
    rmodel.vis.headlight.diffuse[:] = [0.6, 0.6, 0.6]
    renderer = mujoco.Renderer(rmodel, H, W)
    cams = cameras()
    index = []
    for cond in conds:
        # representative seed: first seed where every method's logged outcome equals its modal outcome
        g = log[(log.condition == cond) & log.method.isin(methods)]
        modal = g.groupby("method").success.agg(lambda x: x.mode().iloc[0])
        seed = next(s for s in sorted(g.seed.unique())
                    if all(g[(g.seed == s) & (g.method == mm)].success.iloc[0] == modal[mm] for mm in methods if mm in modal))
        tiles = {}
        for method in methods:
            lg = g[(g.seed == seed) & (g.method == method)]
            logged = lg.iloc[0] if len(lg) else None          # method not part of that test run
            # replay with the episode runner to obtain the official outcome, then render the same run
            env = FR3LiftEnv(rx.G_["cfg"]); m, mu = sample_condition(EXP["conditions"][cond.split(":")[0]][cond.split(":")[1]], seed)
            r = rx.run_episode(env, rx.make_agent(method, env, {"mass": m, "friction": mu}, seed), m, mu, seed)
            close, wide, title, sub, _ = run_and_capture(method, cond, seed, renderer, cams)
            final = (r["success"], r["failure_mode"], bool(r.get("aborted")) and not r.get("harmful"))
            frames = []
            for i, (cimg, s, t) in enumerate(close):
                last = i >= len(close) - 2 * FPS
                left = overlay(cimg, title, sub, s, t, final if last else None)
                frames.append(np.hstack([left, wide[i]]))
            frames += [frames[-1]] * FPS                       # hold the final frame 1 s
            path = f"{out}/{cond.replace(':', '_')}__{method}__seed{seed}.mp4"
            encode(frames, path)
            tiles[method] = [overlay(c, title, sub, s, t, final if i >= len(close) - 2 * FPS else None)
                             for i, (c, s, t) in enumerate(close)]
            index.append({"scenario": a.scenario, "condition": cond, "method": method, "seed": seed, "mass": m, "friction": mu,
                          "replayed_success": r["success"],
                          "logged_success": None if logged is None else bool(logged.success),
                          "replayed_mode": r["failure_mode"], "logged_mode": None if logged is None else logged.failure_mode,
                          "match": None if logged is None else (bool(r["success"]) == bool(logged.success)
                                                               and r["failure_mode"] == logged.failure_mode),
                          "video": path})
            print(f"{cond:20s} {method:14s} seed {seed}: replay={r['success']} logged={None if logged is None else bool(logged.success)} -> {path}")
        if len(methods) < 2:
            continue                                        # single-method render: no comparison grid
        n = max(len(v) for v in tiles.values())
        grid = []
        for i in range(n):
            ims = [tiles[mm][min(i, len(tiles[mm]) - 1)] for mm in methods]
            ims += [np.zeros_like(ims[0])] * (4 - len(ims))
            grid.append(np.vstack([np.hstack(ims[:2]), np.hstack(ims[2:4])]))
        grid += [grid[-1]] * FPS
        encode(grid, f"{out}/{cond.replace(':', '_')}__comparison__seed{seed}.mp4")
    idx = pd.DataFrame(index)
    p = "results/videos/index.csv"
    if os.path.exists(p):
        old = pd.read_csv(p)
        key = lambda df: df.scenario + "|" + df.condition + "|" + df.method
        idx = pd.concat([old[~key(old).isin(set(key(idx)))], idx])
    idx.to_csv(p, index=False)
    renderer.close()
    mm_ = idx[(idx.scenario == a.scenario) & idx.match.notna()].match
    print("replays matching logged outcomes:", int(mm_.astype(bool).sum()), "/", len(mm_))


if __name__ == "__main__":
    main()
