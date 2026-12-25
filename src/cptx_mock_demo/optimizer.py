"""Bayesian-optimisation-style loop: GP surrogate + Expected Improvement.

Pure-stdlib implementation (RBF kernel, Cholesky solve) sized for a demo:
hundreds of observations, candidate set = the 384 plate wells. This is a
teaching-scale re-implementation of the *concept*, not production code.
"""
from __future__ import annotations

import math
from operator import mul

from .simulator import Simulator, Well, plate, true_response


def _dot(a: list[float], b: list[float]) -> float:
    return sum(map(mul, a, b))


def _cholesky(a: list[list[float]]) -> list[list[float]]:
    n = len(a)
    L = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = a[i][j] - _dot(L[i][:j], L[j][:j])
            L[i][j] = math.sqrt(s) if i == j else s / L[j][j]
    return L


def _forward(L: list[list[float]], b: list[float]) -> list[float]:
    """Solve L y = b."""
    y = [0.0] * len(b)
    for i, row in enumerate(L):
        y[i] = (b[i] - _dot(row[:i], y[:i])) / row[i]
    return y


def _solve(L: list[list[float]], b: list[float]) -> list[float]:
    """Solve (L L^T) x = b by forward/back substitution."""
    n = len(b)
    y = _forward(L, b)
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (y[i] - sum(L[k][i] * x[k] for k in range(i + 1, n))) / L[i][i]
    return x


class GaussianProcess:
    def __init__(self, length_scale: float = 0.22, signal: float = 0.35,
                 noise: float = 0.02):
        self.ls, self.signal, self.noise = length_scale, signal, noise
        self.X: list[tuple[float, float]] = []
        self.y_mean = 0.0
        self._L: list[list[float]] = []
        self._alpha: list[float] = []

    def _k(self, a: tuple[float, float], b: tuple[float, float]) -> float:
        d2 = ((a[0] - b[0]) / self.ls) ** 2 + ((a[1] - b[1]) / self.ls) ** 2
        return self.signal ** 2 * math.exp(-0.5 * d2)

    def fit(self, X: list[tuple[float, float]], y: list[float]) -> None:
        self.X = list(X)
        self.y_mean = sum(y) / len(y)
        n = len(y)
        K = [[self._k(X[i], X[j]) + (self.noise ** 2 if i == j else 0.0)
              for j in range(n)] for i in range(n)]
        self._L = _cholesky(K)
        self._alpha = _solve(self._L, [v - self.y_mean for v in y])

    def predict(self, x: tuple[float, float]) -> tuple[float, float]:
        ks = [self._k(x, xi) for xi in self.X]
        mean = self.y_mean + _dot(ks, self._alpha)
        v = _forward(self._L, ks)  # var = k(x,x) - ||L^-1 ks||^2
        var = max(self.signal ** 2 - _dot(v, v), 1e-12)
        return mean, math.sqrt(var)


def expected_improvement(mean: float, std: float, best: float,
                         xi: float = 0.01) -> float:
    if std <= 1e-12:
        return 0.0
    z = (mean - best - xi) / std
    cdf = 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))
    pdf = math.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi)
    return (mean - best - xi) * cdf + std * pdf


def pca_2d(features: list[list[float]]) -> list[tuple[float, float]]:
    """First two principal components via power iteration (demo-scale)."""
    n, d = len(features), len(features[0])
    means = [sum(f[j] for f in features) / n for j in range(d)]
    X = [[f[j] - means[j] for j in range(d)] for f in features]
    cov = [[sum(X[i][a] * X[i][b] for i in range(n)) / n for b in range(d)]
           for a in range(d)]

    def top_component(exclude: list[float] | None) -> list[float]:
        v = [1.0 / math.sqrt(d)] * d
        for _ in range(200):
            w = [sum(cov[a][b] * v[b] for b in range(d)) for a in range(d)]
            if exclude is not None:
                dot = sum(w[i] * exclude[i] for i in range(d))
                w = [w[i] - dot * exclude[i] for i in range(d)]
            norm = math.sqrt(sum(t * t for t in w)) or 1.0
            v = [t / norm for t in w]
        return v

    pc1 = top_component(None)
    pc2 = top_component(pc1)
    return [(sum(row[j] * pc1[j] for j in range(d)),
             sum(row[j] * pc2[j] for j in range(d))) for row in X]


def run_optimisation(rounds: int = 8, batch: int = 6, seed: int = 7,
                     initial: int = 24) -> dict:
    """Initial space-filling design, then GP+EI batches. Deterministic."""
    sim = Simulator(seed=seed)
    wells = plate()
    # Space-filling start: every 4th row/col offset grid, capped at `initial`.
    start = [w for w in wells if w.row % 4 == 3 and w.col % 4 == 2][:initial]
    observed: dict[str, tuple[Well, float]] = {}
    history = []

    def record(round_no: int, chosen: list[Well]) -> None:
        for w in chosen:
            observed[w.label] = (w, sim.measure(w))
        best_well, best_val = max(observed.values(), key=lambda t: t[1])
        history.append({
            "round": round_no,
            "measured_total": len(observed),
            "best_well": best_well.label,
            "best_value": round(best_val, 4),
            "best_true": round(true_response(best_well.x, best_well.y), 4),
            "chosen": [w.label for w in chosen],
        })

    snapshots: list[dict] = []

    def snapshot() -> None:
        gp_s = GaussianProcess()
        gp_s.fit([(w.x, w.y) for w, _ in observed.values()],
                 [v for _, v in observed.values()])
        snapshots.append({w.label: round(gp_s.predict((w.x, w.y))[0], 4)
                          for w in wells})

    record(0, start)
    snapshot()
    gp = GaussianProcess()
    for r in range(1, rounds + 1):
        X = [(w.x, w.y) for w, _ in observed.values()]
        y = [v for _, v in observed.values()]
        gp.fit(X, y)
        best = max(y)
        scored = []
        for w in wells:
            if w.label in observed:
                continue
            mean, std = gp.predict((w.x, w.y))
            scored.append((expected_improvement(mean, std, best), w))
        scored.sort(key=lambda t: -t[0])
        chosen: list[Well] = []
        for _, w in scored:  # greedy batch with a minimum separation
            if all(abs(w.row - c.row) + abs(w.col - c.col) >= 3 for c in chosen):
                chosen.append(w)
            if len(chosen) == batch:
                break
        record(r, chosen)
        snapshot()

    predicted = snapshots[-1]
    optimum = max(wells, key=lambda w: true_response(w.x, w.y))
    return {
        "seed": seed, "rounds": rounds, "batch": batch,
        "wells_total": len(wells), "measured_total": len(observed),
        "history": history,
        "observed": {k: round(v, 4) for k, (_, v) in observed.items()},
        "predicted": predicted,
        "predicted_by_round": snapshots,
        "true_optimum_well": optimum.label,
        "true_optimum_value": round(true_response(optimum.x, optimum.y), 4),
        "note": "All data synthetic; generated by cptx_mock_demo.simulator.",
    }
