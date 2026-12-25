"""Synthetic high-throughput-screening (HTS) well-plate simulator.

Everything here is invented for demonstration: a generic two-factor response
surface, a generic spatial plate bias, and seeded Gaussian noise. No employer
code, data, hardware parameters, or process details are reproduced.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

ROWS, COLS = 16, 24          # 384-well plate geometry (public standard format)
WELLS = ROWS * COLS          # 384


@dataclass(frozen=True)
class Well:
    row: int                 # 0..15
    col: int                 # 0..23
    x: float                 # Factor A, normalised 0..1
    y: float                 # Factor B, normalised 0..1

    @property
    def label(self) -> str:
        return f"{chr(ord('A') + self.row)}{self.col + 1:02d}"


def plate() -> list[Well]:
    """All 384 wells; Factor A varies across columns, Factor B down rows."""
    return [
        Well(r, c, c / (COLS - 1), r / (ROWS - 1))
        for r in range(ROWS)
        for c in range(COLS)
    ]


def true_response(x: float, y: float) -> float:
    """Invented ground-truth surface: one main optimum, one decoy shoulder."""
    main = math.exp(-(((x - 0.68) / 0.16) ** 2 + ((y - 0.34) / 0.20) ** 2))
    decoy = 0.55 * math.exp(-(((x - 0.22) / 0.13) ** 2 + ((y - 0.78) / 0.15) ** 2))
    ridge = 0.18 * math.exp(-(((x - y - 0.30) / 0.10) ** 2))
    return main + decoy + ridge


def spatial_bias(row: int, col: int) -> float:
    """Generic edge/gradient plate artefact the optimiser must not chase."""
    edge = 0.04 if row in (0, ROWS - 1) or col in (0, COLS - 1) else 0.0
    return edge + 0.03 * (col / (COLS - 1)) - 0.02 * (row / (ROWS - 1))


class Simulator:
    """Seeded, deterministic mock instrument."""

    def __init__(self, seed: int = 7, noise: float = 0.015):
        self._rng = random.Random(seed)
        self.noise = noise
        self.measured = 0

    def measure(self, well: Well) -> float:
        self.measured += 1
        value = true_response(well.x, well.y) + spatial_bias(well.row, well.col)
        return value + self._rng.gauss(0.0, self.noise)

    def synthetic_features(self, well: Well, dims: int = 8) -> list[float]:
        """Invented multi-channel readout per well (for the PCA illustration)."""
        base = true_response(well.x, well.y)
        return [
            base * math.sin(0.7 * (i + 1)) + 0.3 * well.x * math.cos(i)
            + 0.2 * well.y * math.sin(2 * i) + self._rng.gauss(0.0, 0.01)
            for i in range(dims)
        ]
