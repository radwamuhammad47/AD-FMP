"""Write a machine-readable record of software, hardware and code versions to logs/versions.json."""
import json, os, platform, subprocess, sys, datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import importlib.metadata as md
from src.base_policy import policy_checksum

def sh(cmd):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception as e:  # noqa: BLE001
        return f"unavailable: {e}"

rec = {
    "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
    "python": sys.version,
    "platform": platform.platform(),
    "cpu": sh("lscpu | grep 'Model name' | sed 's/.*: *//'"),
    "gpu": sh("nvidia-smi --query-gpu=name,driver_version --format=csv,noheader"),
    "packages": {d.metadata["Name"]: d.version for d in md.distributions()},
    "git_commit": sh("git rev-parse HEAD"),
    "git_dirty": bool(sh("git status --porcelain")),
    "menagerie_commit": "bf756430b615819654b640f321c71ba5c3ebeef8",
    "frozen_policy_checksum": policy_checksum(),
}
os.makedirs("logs", exist_ok=True)
with open("logs/versions.json", "w") as f:
    json.dump(rec, f, indent=2, sort_keys=True)
print(json.dumps({k: rec[k] for k in ["python", "frozen_policy_checksum", "git_commit"]}, indent=1))
