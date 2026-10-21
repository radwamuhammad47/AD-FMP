"""FR3 + Franka Hand lift environment (MuJoCo).

The simulated robot emulates the FR3 interface used by real deployments:
  * Cartesian impedance control with model-based gravity compensation, including a
    *configured payload* (as set on a real FR3 with ``setLoad``).
  * A collision reflex: motion aborts when the estimated external force (measured wrist
    force minus the force predicted from the configured payload) exceeds a threshold
    (emulates ``setCollisionBehavior``).
  * A Franka Hand emulation with ``move(width)`` and ``grasp(force)`` commands.

Modifications to the vendored Menagerie models (applied via MjSpec, files untouched):
  1. Franka Hand attached to the FR3 flange (same mounting as Menagerie's Panda).
  2. Arm position actuators replaced by torque motors (limits from the FR3 model).
  3. Hand position actuator replaced by a tendon force motor; a velocity-limited,
     force-saturated loop emulates the hand firmware.
  4. A wrist force/torque sensor site and a TCP site (0.1034 m from the flange) added.
  5. Floor and a free block added. Block mass/inertia and pad friction are set per episode.
  6. Each finger's 5 collision pads replaced (for contact only) by one flat pad (see build_model).
  7. Arm joint ``frictionloss`` set to 0. The real FR3 closes its torque loop on link-side
     torque sensors, which largely cancels joint friction. Uncompensated, it caused a ~4 mm dead-band.

Hidden physical parameters (mass, friction) live in ``self._true`` and are never part of
the observation dictionary.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

import mujoco
import numpy as np
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FR3_XML = os.path.join(ROOT, "assets/menagerie/franka_fr3/fr3.xml")
HAND_XML = os.path.join(ROOT, "assets/menagerie/franka_hand/hand.xml")
G = 9.81


def load_config(path: str | None = None) -> dict:
    with open(path or os.path.join(ROOT, "configs/nominal.yaml")) as f:
        return yaml.safe_load(f)


def build_model(cfg: dict) -> mujoco.MjModel:
    arm = mujoco.MjSpec.from_file(FR3_XML)
    hand = mujoco.MjSpec.from_file(HAND_XML)
    for spec in (arm, hand):
        for k in list(spec.keys):
            spec.delete(k)
        for a in list(spec.actuators):
            spec.delete(a)
    # Replace the 5 per-finger collision pads with one flat pad covering the same contact patch
    # (finger-frame y in [0, 0.004], z in [0.036, 0.054]). The 8 point-like corner pads gave a
    # contact set that ejected the block numerically during slip.
    pc = cfg["gripper"]["pad"]
    for fname in ("left_finger", "right_finger"):
        fb = hand.body(fname)
        for g in fb.geoms:
            if g.contype or g.conaffinity:
                g.contype, g.conaffinity = 0, 0
        fb.add_geom(name=f"{fname}_pad", type=mujoco.mjtGeom.mjGEOM_BOX, size=pc["half_size"],
                    pos=pc["pos"], condim=pc["condim"], group=3, mass=0, rgba=[0.1, 0.1, 0.1, 1])
    hb = hand.body("hand")
    hb.quat = [0.9238795, 0, 0, -0.3826834]
    hb.add_site(name="wrist_ft", pos=[0, 0, 0])
    hb.add_site(name="tcp", pos=[0, 0, 0.1034])
    arm.site("attachment_site").attach_body(hb, "hand_", "")

    s = cfg["sim"]
    arm.option.timestep = s["timestep"]
    arm.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC if s["cone"] == "elliptic" else mujoco.mjtCone.mjCONE_PYRAMIDAL
    arm.option.impratio = s["impratio"]
    arm.option.noslip_iterations = s["noslip_iterations"]

    for i in range(7):
        arm.joint(f"fr3_joint{i + 1}").frictionloss = 0.0
    lim = cfg["robot"]["tau_limit"]
    for i in range(7):
        arm.add_actuator(name=f"tau{i + 1}", target=f"fr3_joint{i + 1}",
                         trntype=mujoco.mjtTrn.mjTRN_JOINT, ctrlrange=[-lim[i], lim[i]], ctrllimited=True)
    # Tendon "split" length = 0.5*(q1+q2). With gear=2 the moment on each finger is 1, so actuator
    # force = force on each finger, and actuator velocity = 2 * finger speed.
    # Two actuators emulate the hand firmware: a low-gain velocity servo for free motion
    # (move / closing until contact) and a force motor that applies the grasp force after contact.
    # A single stiff force-limited servo chattered (explicit-stability limit of the 0.115 kg finger).
    fmax = cfg["gripper"]["max_force"]
    kv = cfg["gripper"]["velocity_gain"]
    arm.add_actuator(name="grip_vel", target="hand_split", trntype=mujoco.mjtTrn.mjTRN_TENDON,
                     gear=[2, 0, 0, 0, 0, 0], ctrlrange=[-1, 1], ctrllimited=True,
                     forcerange=[-fmax, fmax], forcelimited=True,
                     gaintype=mujoco.mjtGain.mjGAIN_FIXED, gainprm=[kv] + [0] * 9,
                     biastype=mujoco.mjtBias.mjBIAS_AFFINE, biasprm=[0, 0, -kv] + [0] * 7)
    arm.add_actuator(name="grip_force", target="hand_split", trntype=mujoco.mjtTrn.mjTRN_TENDON,
                     gear=[2, 0, 0, 0, 0, 0], ctrlrange=[-fmax, fmax], ctrllimited=True)
    arm.add_sensor(name="wrist_force", type=mujoco.mjtSensor.mjSENS_FORCE,
                   objtype=mujoco.mjtObj.mjOBJ_SITE, objname="hand_wrist_ft")
    arm.add_sensor(name="wrist_torque", type=mujoco.mjtSensor.mjSENS_TORQUE,
                   objtype=mujoco.mjtObj.mjOBJ_SITE, objname="hand_wrist_ft")

    w = arm.worldbody
    w.add_light(pos=[0, 0, 2], dir=[0, 0, -1])
    w.add_geom(name="floor", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[2, 2, 0.05],
               friction=[cfg["block"]["floor_friction"], 0.005, 0.0001], rgba=[0.3, 0.35, 0.4, 1])
    hs = cfg["block"]["half_size"]
    blk = w.add_body(name="block", pos=[*cfg["block"]["init_xy"], hs[2]])
    blk.add_freejoint(name="block_free")
    blk.add_geom(name="block_geom", type=mujoco.mjtGeom.mjGEOM_BOX, size=hs,
                 mass=cfg["block"]["nominal_mass"], rgba=[0.8, 0.3, 0.2, 1],
                 friction=[cfg["block"]["block_geom_friction"], 0.005, 0.0001])
    return arm.compile()


@dataclass
class RobotState:
    """Robot-side configuration that a correction layer may legitimately change."""
    load_mass: float = 0.0                      # configured payload (kg), like FR3 setLoad
    grip_mode: str = "move"                     # "move" (width control) or "grasp" (force control)
    grip_width: float = 0.08                    # m, total opening target for move
    grip_force: float = 0.0                     # N per finger for grasp
    grasp_phase: str = "approach"               # firmware sub-state of grasp: approach -> force
    grasp_t: float = 0.0
    reflex: bool = False                        # latched collision reflex
    f_ext_filt: np.ndarray = field(default_factory=lambda: np.zeros(3))


class FR3LiftEnv:
    """Low-level simulated robot. The agent sets Cartesian targets and gripper/load commands."""

    def __init__(self, cfg: dict | None = None):
        self.cfg = cfg or load_config()
        self.model = build_model(self.cfg)
        self.data = mujoco.MjData(self.model)
        m = self.model
        self.arm_dofs = np.arange(7)
        self.finger_qpos = [m.joint("hand_finger_joint1").qposadr[0], m.joint("hand_finger_joint2").qposadr[0]]
        self.finger_dof = [m.joint("hand_finger_joint1").dofadr[0], m.joint("hand_finger_joint2").dofadr[0]]
        self.block_bid = m.body("block").id
        self.block_gid = m.geom("block_geom").id
        self.block_qadr = m.joint("block_free").qposadr[0]
        self.tcp_sid = m.site("hand_tcp").id
        self.ft_sid = m.site("hand_wrist_ft").id
        self.hand_bid = m.body("hand_hand").id
        self.finger_bids = {m.body("hand_left_finger").id, m.body("hand_right_finger").id}
        self.finger_gids = [m.geom("hand_left_finger_pad").id, m.geom("hand_right_finger_pad").id]
        self.floor_gid = m.geom("floor").id
        # mass below the wrist sensor (hand + fingers): used to subtract the tool weight
        self.tool_mass = float(sum(m.body_mass[b] for b in [self.hand_bid, *self.finger_bids]))
        self.dt = m.opt.timestep
        self.ctrl_dt = self.dt * self.cfg["sim"]["control_decimation"]
        r = self.cfg["robot"]
        self.K = np.diag(r["cart_stiffness"]).astype(float)
        self.tau_lim = np.array(r["tau_limit"], float)
        self.home_q = np.array(r["home_q"], float)
        self.state = RobotState()
        self._true = {}
        self.t = 0.0
        self.x_des = np.zeros(3)
        self.v_des = np.zeros(3)
        self.a_des = np.zeros(3)
        self.R_des = np.eye(3)
        self._jacp = np.zeros((3, m.nv))
        self._jacr = np.zeros((3, m.nv))

    # ------------------------------------------------------------------ setup
    def reset(self, mass: float, friction: float, rng: np.random.Generator) -> dict:
        m, d, b = self.model, self.data, self.cfg["block"]
        self._true = {"mass": float(mass), "friction": float(friction)}
        hs = np.array(b["half_size"])
        m.body_mass[self.block_bid] = mass
        m.body_inertia[self.block_bid] = mass / 3.0 * np.array(
            [hs[1] ** 2 + hs[2] ** 2, hs[0] ** 2 + hs[2] ** 2, hs[0] ** 2 + hs[1] ** 2])
        for g in self.finger_gids:
            m.geom_friction[g, 0] = friction
        mujoco.mj_resetData(m, d)
        mujoco.mj_setConst(m, d)      # refresh body_invweight etc. after changing mass/inertia
        d.qpos[:7] = self.home_q
        d.qpos[self.finger_qpos] = 0.04
        xy = np.array(b["init_xy"]) + rng.uniform(-b["init_xy_noise"], b["init_xy_noise"], 2)
        yaw = rng.uniform(-b["init_yaw_noise"], b["init_yaw_noise"])
        a = self.block_qadr
        d.qpos[a:a + 3] = [xy[0], xy[1], hs[2]]
        d.qpos[a + 3:a + 7] = [np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)]
        mujoco.mj_forward(m, d)
        self.state = RobotState()
        self.t = 0.0
        self.x_des = d.site_xpos[self.tcp_sid].copy()
        self.v_des = np.zeros(3)
        self.a_des = np.zeros(3)
        self.R_des = d.site_xmat[self.tcp_sid].reshape(3, 3).copy()
        self.rng = rng
        self._over_k = 0
        self.stats = {"reflex_events": 0, "peak_grip_force": 0.0, "peak_ext_force": 0.0, "damaged": False,
                      "workspace_violation": False}
        # settle the block and the controller
        for _ in range(int(0.3 / self.ctrl_dt)):
            self.step()
        return self.observe()

    # ------------------------------------------------------------------ commands
    def set_target(self, pos: np.ndarray, yaw: float | None = None):
        """Cartesian TCP target. Clipped to the workspace and to the maximum target speed."""
        if self.state.reflex:
            self.v_des = np.zeros(3)
            self.a_des = np.zeros(3)
            return                                   # motion aborted until clear_reflex()
        r = self.cfg["robot"]
        pos = np.asarray(pos, float)
        clipped = np.clip(pos, r["workspace_min"], r["workspace_max"])
        if not np.allclose(clipped, pos):
            self.stats["workspace_violation"] = True
        step = clipped - self.x_des
        max_step = r["max_ee_speed"] * self.ctrl_dt
        n = np.linalg.norm(step)
        if n > max_step:
            step *= max_step / n
        self.x_des = self.x_des + step
        v_new = step / self.ctrl_dt
        self.a_des = (v_new - self.v_des) / self.ctrl_dt
        self.v_des = v_new
        if yaw is not None:
            # TCP pointing down; hand x-axis (finger direction) rotated by yaw about world z
            c, s = np.cos(yaw), np.sin(yaw)
            base = np.array([[1, 0, 0], [0, -1, 0], [0, 0, -1]], float)   # home TCP frame
            self.R_des = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ base

    def grip_move(self, width: float):
        self.state.grip_mode, self.state.grip_width = "move", float(np.clip(width, 0.0, 0.08))

    def grip_grasp(self, force: float):
        f = float(np.clip(force, 0.0, self.cfg["gripper"]["max_force"]))
        if self.state.grip_mode != "grasp":
            self.state.grasp_phase, self.state.grasp_t = "approach", 0.0
        elif self.state.grasp_phase == "force" and f != self.state.grip_force:
            self.state.grasp_t = self.cfg["gripper"]["force_ramp_time"]   # in-grasp force change: no re-ramp
        self.state.grip_mode, self.state.grip_force = "grasp", f

    def set_load(self, mass: float):
        self.state.load_mass = float(max(0.0, mass))

    def clear_reflex(self):
        """Emulates automaticErrorRecovery(): re-arms the robot at its current pose."""
        self.state.reflex = False
        self.state.f_ext_filt[:] = 0.0
        self.x_des = self.data.site_xpos[self.tcp_sid].copy()
        self.v_des = np.zeros(3)
        self.a_des = np.zeros(3)

    # ------------------------------------------------------------------ low level
    def _arm_torque(self) -> np.ndarray:
        m, d = self.model, self.data
        mujoco.mj_jacSite(m, d, self._jacp, self._jacr, self.tcp_sid)
        J = np.vstack([self._jacp[:, :7], self._jacr[:, :7]])
        x = d.site_xpos[self.tcp_sid]
        R = d.site_xmat[self.tcp_sid].reshape(3, 3)
        e_rot = 0.5 * (np.cross(R[:, 0], self.R_des[:, 0]) + np.cross(R[:, 1], self.R_des[:, 1])
                       + np.cross(R[:, 2], self.R_des[:, 2]))
        err = np.concatenate([self.x_des - x, e_rot])
        v = J @ d.qvel[:7] - np.concatenate([self.v_des, np.zeros(3)])     # velocity feedforward
        # damping shaped by the task-space inertia: D_ii = 2*zeta*sqrt(K_ii * Lambda_ii)
        M = np.zeros((m.nv, m.nv))
        mujoco.mj_fullM(m, d, M)
        Lam = np.linalg.inv(J @ np.linalg.solve(M[:7, :7], J.T) + 1e-6 * np.eye(6))
        zeta = self.cfg["robot"]["damping_ratio"]
        D = np.diag(2 * zeta * np.sqrt(np.diag(self.K) * np.clip(np.diag(Lam), 1e-3, None)))
        F = self.K @ err - D @ v + Lam[:, :3] @ self.a_des          # acceleration feedforward
        tau = J.T @ F
        # null-space posture task
        Jpinv = np.linalg.pinv(J)
        kn = self.cfg["robot"]["nullspace_stiffness"]
        tau_null = kn * (self.home_q - d.qpos[:7]) - 2 * np.sqrt(kn) * d.qvel[:7]
        tau += (np.eye(7) - J.T @ Jpinv.T) @ tau_null
        # gravity/Coriolis of robot + configured payload at the TCP (like FR3 setLoad)
        tau += d.qfrc_bias[:7]
        tau += self._jacp[:, :7].T @ np.array([0, 0, self.state.load_mass * G])
        return np.clip(tau, -self.tau_lim, self.tau_lim)

    def _grip_command(self) -> tuple[float, float]:
        """Hand firmware emulation. Returns (velocity-servo command, force-motor command)."""
        d, g, st = self.data, self.cfg["gripper"], self.state
        qf = d.qpos[self.finger_qpos[0]]          # per-finger opening (0 = closed, 0.04 = open)
        vf = d.qvel[self.finger_dof[0]]
        if st.grip_mode == "move":
            st.grasp_phase, st.grasp_t = "approach", 0.0
            return 2.0 * np.clip((st.grip_width / 2 - qf) * 20.0, -g["speed"], g["speed"]), 0.0
        if st.grasp_phase == "approach":
            st.grasp_t += self.dt
            if st.grasp_t > 0.05 and abs(vf) < 0.2 * g["speed"]:      # stalled on contact (or closed)
                st.grasp_phase, st.grasp_t = "force", 0.0
            return -2.0 * g["speed"], 0.0
        st.grasp_t += self.dt
        ramp = min(1.0, st.grasp_t / g["force_ramp_time"])
        return 0.0, -ramp * st.grip_force

    def wrist_wrench_world(self) -> np.ndarray:
        """Force exerted on the tool (hand subtree) by the arm, world frame, minus tool weight.
        Positive z = arm is holding up extra load (payload weight)."""
        d = self.data
        f_site = d.sensordata[0:3]
        R = d.site_xmat[self.ft_sid].reshape(3, 3)
        f_world = R @ f_site
        return f_world - np.array([0, 0, self.tool_mass * G])

    def step(self):
        """Advance one control period (control_decimation physics steps)."""
        m, d, st, r = self.model, self.data, self.state, self.cfg["robot"]
        alpha = self.dt / (r["reflex_filter_tau"] + self.dt)
        for _ in range(self.cfg["sim"]["control_decimation"]):
            d.ctrl[:7] = self._arm_torque()
            v_cmd, f_cmd = self._grip_command()
            # servo is disabled (zero force range) while the force motor holds the grasp
            self.model.actuator_forcerange[7] = [0, 0] if self.state.grasp_phase == "force" else \
                [-self.cfg["gripper"]["max_force"], self.cfg["gripper"]["max_force"]]
            d.ctrl[7], d.ctrl[8] = v_cmd, f_cmd
            mujoco.mj_step(m, d)
            f_ext = self.wrist_wrench_world() - np.array([0, 0, st.load_mass * G])
            st.f_ext_filt = (1 - alpha) * st.f_ext_filt + alpha * f_ext
            if not st.reflex and np.linalg.norm(st.f_ext_filt) > r["reflex_force_threshold"]:
                st.reflex = True
                self.stats["reflex_events"] += 1
                self.x_des = d.site_xpos[self.tcp_sid].copy()
                self.v_des = np.zeros(3)
                self.a_des = np.zeros(3)
        self.t += self.ctrl_dt
        gf = self.contact_grip_force()
        self.stats["peak_grip_force"] = max(self.stats["peak_grip_force"], gf)
        self.stats["peak_ext_force"] = max(self.stats["peak_ext_force"], float(np.linalg.norm(st.f_ext_filt)))
        # damage = contact force above the object's limit sustained for >= damage_min_duration
        # (single-step spikes when a pad slides off the block edge during a slip are not crushing)
        self._over_k = self._over_k + 1 if gf > self.cfg["block"]["max_grip_force"] else 0
        if self._over_k * self.ctrl_dt >= self.cfg["block"]["damage_min_duration"] - 1e-9:
            self.stats["damaged"] = True

    # ------------------------------------------------------------------ sensing
    def contact_grip_force(self) -> float:
        """Mean normal force between fingers and block (ground truth, used for damage check only)."""
        d, m = self.data, self.model
        tot = np.zeros(2)
        f6 = np.zeros(6)
        for i in range(d.ncon):
            c = d.contact[i]
            pair = {c.geom1, c.geom2}
            if self.block_gid in pair:
                other = c.geom2 if c.geom1 == self.block_gid else c.geom1
                b = m.geom_bodyid[other]
                if b in self.finger_bids:
                    mujoco.mj_contactForce(m, d, i, f6)
                    tot[0 if b == min(self.finger_bids) else 1] += abs(f6[0])
        return float(tot.mean())

    def observe(self) -> dict:
        """Noisy observation available to policy, monitor and diagnosis. No hidden labels."""
        d, s, rng = self.data, self.cfg["sensors"], self.rng
        a = self.block_qadr
        obj = d.qpos[a:a + 3] + rng.normal(0, s["object_pos_noise"], 3)
        q = d.qpos[a + 3:a + 7]
        yaw = 2 * np.arctan2(q[3], q[0])
        return {
            "t": self.t,
            "ee_pos": d.site_xpos[self.tcp_sid] + rng.normal(0, s["ee_pos_noise"], 3),
            "ee_target": self.x_des.copy(),
            "obj_pos": obj,
            "obj_yaw": float(yaw),
            "width": float(2 * d.qpos[self.finger_qpos[0]] + rng.normal(0, s["width_noise"])),
            "f_ext": self.state.f_ext_filt + rng.normal(0, s["wrench_noise"], 3),
            "wrench_load": self.wrist_wrench_world() + rng.normal(0, s["wrench_noise"], 3),
            "tau_cmd": self.data.ctrl[:7].copy(),
            "load_mass_cfg": self.state.load_mass,
            "grip_force_cmd": self.state.grip_force if self.state.grip_mode == "grasp" else 0.0,
            "reflex": self.state.reflex,
        }

    # evaluation-only access
    def true_params(self) -> dict:
        return dict(self._true)

    def object_height(self) -> float:
        return float(self.data.qpos[self.block_qadr + 2] - self.cfg["block"]["half_size"][2])
