# Phase 0 — Machine inspection (2026-10-21)
All commands read-only. Nothing installed or modified.

Commands: uname -a; cat /etc/os-release; lscpu; free -h; df -h; nvidia-smi --query-gpu=...; lspci;
<tool> --version for python3 pip git gcc g++ make cmake conda mamba docker; conda env list;
ls /dev/ttyUSB* /dev/ttyACM*; lsusb; ip -brief addr; ls /opt/ros; du -xsh (caches, envs).

| Item | Result |
|---|---|
| OS | Ubuntu 24.04.4 LTS, kernel 6.8.1-1015-realtime (PREEMPT_RT), x86_64 |
| CPU | Intel i7-13700F, 16 cores / 24 threads, max 5.2 GHz, AVX2 |
| RAM | 31 GiB total, ~19 GiB available; swap 8 GiB (7.2 GiB used) |
| GPU | NVIDIA RTX 4080, 16 GiB VRAM, driver 580.178.04 (working) |
| Disk | / 915G, **2.1G free (100% used)** |
| Large reclaimable dirs (not touched) | ~/.cache/pip 24G, ~/.cache/huggingface 45G, ~/miniforge3/pkgs 3.0G |
| Python | system 3.12.3 (venv + ensurepip OK), pip 24.0 |
| Conda | miniforge3, conda 26.1.1, mamba 2.5.0; 8 existing envs (not to be modified) |
| Git / compilers | git 2.43.0, gcc/g++ 13.3.0, make 4.3, cmake 3.28.3 |
| Docker | 29.8.0, user in docker group |
| ROS | /opt/ros/jazzy present |
| Physical robot | none detected (no ttyUSB/ttyACM, no robot USB devices, ethernet down) |
| Existing project files | AD-FMP empty. ~/.cache/robot_descriptions/mujoco_menagerie (2.0G) present. |
| Existing env w/ MuJoCo | xr1: mujoco 3.6.0, gymnasium 0.29.1, numpy 2.2.6, scipy 1.15.3, torch 2.11.0+cu130 (reference only) |
