"""Sampling of hidden physical conditions from config ranges (evaluation side only)."""
from __future__ import annotations

import os

import numpy as np
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_experiments(path: str | None = None) -> dict:
    with open(path or os.path.join(ROOT, "configs/experiments.yaml")) as f:
        return yaml.safe_load(f)


def sample_condition(ranges: dict, seed: int) -> tuple[float, float]:
    """Deterministic (mass, friction) for a seed; independent stream from the episode rng."""
    rng = np.random.default_rng([seed, 7919])
    return float(rng.uniform(*ranges["mass"])), float(rng.uniform(*ranges["friction"]))


def region_label(mass: float, friction: float, exp: dict) -> str:
    r = exp["hypothesis_regions"]
    heavy, slippery = mass > r["mass_threshold"], friction < r["friction_threshold"]
    return {(False, False): "H4", (True, False): "H1", (False, True): "H2", (True, True): "H3"}[(heavy, slippery)]


def seed_range(exp: dict, name: str) -> range:
    a, b = exp["seeds"][name]
    return range(a, b)
