import sys; import os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import numpy as np, time
from src.environment import FR3LiftEnv, load_config
from src.base_policy import FrozenLiftPolicy, apply_action
ns=int(sys.argv[1]); dt=float(sys.argv[2])
cfg=load_config(); cfg["sim"]["noslip_iterations"]=ns; cfg["sim"]["timestep"]=dt; cfg["sim"]["control_decimation"]=int(round(0.01/dt))
env = FR3LiftEnv(cfg)
def grasp_hold(mass,mu,F):
    rng=np.random.default_rng(0); obs=env.reset(mass,mu,rng); pol=FrozenLiftPolicy(env.ctrl_dt); pol.reset(obs,0.03)
    pol.p["grasp_force"]=F; pol.p["load_mass"]=mass
    while pol.phase!="hold":
        a=pol.act(obs); apply_action(env,a); env.step(); obs=env.observe()
t0=time.time(); print(f"noslip={ns} dt={dt}")
# creep test: constant force at 2x required, hold 3 s
for (mass,mu) in [(0.5,0.8),(1.5,0.8),(1.5,0.4)]:
    pred=mass*9.81/(2*mu); grasp_hold(mass,mu,2*pred)
    rel=lambda: env.data.site_xpos[env.tcp_sid][2]-env.object_height()
    r0=rel()
    for _ in range(300): env.step()
    print(f"  creep m={mass} mu={mu} F=2x: object slip relative to fingers over 3s = {1000*(rel()-r0):.3f} mm")
print("  m    mu   F_pred  F_slip  ratio")
for (mass, mu) in [(0.5,0.8),(1.0,0.8),(1.5,0.8),(0.5,0.3),(1.0,0.4),(1.5,0.5)]:
    pred=mass*9.81/(2*mu); grasp_hold(mass,mu,45.0)
    for _ in range(50): env.step()
    rel=lambda: env.data.site_xpos[env.tcp_sid][2]-env.object_height()
    r0=rel(); F=45.0; Fs=None
    while F>0.5:
        F-=0.05; env.grip_grasp(F); env.step()          # 5 N/s ramp-down
        if rel()-r0>0.002: Fs=F; break                   # 2 mm slip relative to fingers
    print(f"  {mass:.1f}  {mu:.2f}  {pred:6.2f}  {Fs if Fs is None else round(Fs,2)!s:>6}  {'' if Fs is None else round(Fs/pred,3)}")
print(f"  wall {time.time()-t0:.1f}s")
