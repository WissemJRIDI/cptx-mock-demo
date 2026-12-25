# Mock HTS Optimiser — synthetic demo

Closed-loop Bayesian optimisation on an invented 384-well plate: GP surrogate + Expected Improvement, pure Python stdlib.

[![CI](https://github.com/WissemJRIDI/cptx-mock-demo/actions/workflows/ci.yml/badge.svg)](https://github.com/WissemJRIDI/cptx-mock-demo/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

[Demo](#this-demos-own-run-seed-7-reproducible) · [Case study](docs/CASE_STUDY.md) · [Method](docs/METHOD.md) · [Reproducibility](docs/REPRODUCIBILITY.md) · [Changelog](CHANGELOG.md) · [Report bug](https://github.com/WissemJRIDI/cptx-mock-demo/issues)

![Real screen capture: running the optimiser live with seed 7, generated plate/convergence frames round by round, a seed-42 rerun, and the test suite](demo/demo.gif)

*Real capture, not an illustration: the seed-7 run executing live, the
frames it generates shown round by round (best H19 = 0.639 → F16 =
1.146, 72/384 wells), a seed-42 rerun, and the unit tests passing.
MP4 with burned-in captions: [demo/demo.mp4](demo/demo.mp4) +
[captions.srt](demo/captions.srt); re-record with
[`scripts/record_real_demo.py`](scripts/record_real_demo.py).
`scripts/make_demo.py` still generates the frames, SFX and its own
generated cut (running it overwrites `demo/demo.gif`); shot script in
[`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md).*

A small, self-contained re-implementation of the *concept* behind closed-loop
high-throughput screening (HTS) optimisation: a Gaussian-process surrogate
models an unknown response surface, Expected Improvement chooses the next
batch of wells to measure, and the loop converges on the optimum while
measuring only a fraction of the plate.

> **Synthetic data only.** The response surface, plate artefacts, noise and
> multi-channel readouts in this repo are invented for demonstration. This is
> not employer code, contains no employer data, and reveals no hardware,
> process, or internal-system details. It exists so the approach can be shown
> and run publicly without any of that.

## Case study (moderate detail)

**Problem.** In HTS, each plate run is expensive in time and material, and the
interesting region of a multi-factor space is usually a small part of it.
Measuring everything on a dense grid wastes most wells; measuring too little
misses the optimum. The question is which wells to measure *next*, given
everything measured so far.

**Approach (concept level).**

1. **Dimensionality reduction first.** Raw per-well readouts are
   high-dimensional and correlated. PCA compresses them to a few components
   that carry most of the variance, which makes the surrogate's job tractable
   and its uncertainty meaningful. (`pca_2d` in `optimizer.py` illustrates
   this on invented 8-channel readouts.)
2. **GP surrogate.** A Gaussian process with an RBF kernel models response
   *and* uncertainty over the factor space — the uncertainty is the point:
   it tells the loop where it is ignorant, not just where it expects good
   results.
3. **Expected Improvement acquisition.** Each round scores every unmeasured
   well by expected improvement over the current best, balancing exploration
   (high uncertainty) against exploitation (high predicted response), then
   takes a batch with a minimum separation so wells don't duplicate each
   other.
4. **Closed loop.** Measure the batch, refit, repeat. No human picks wells
   between rounds.

```mermaid
flowchart LR
    A[Space-filling design] --> B[Measure batch]
    B --> C[PCA + GP surrogate]
    C --> D[EI scoring]
    D --> E[Next batch]
    E --> B
```

**Headline results from the original work** (reported, not reproduced here —
this demo's numbers are its own, below):

| 0.92 | 384 | 0 |
|---|---|---|
| cross-validated score | wells per plate | manual interventions per run |

**Stack of the original work:** Python, GP/Bayesian-optimisation tooling,
PCA, plate-reader data pipelines. This demo deliberately uses only the
Python standard library (Pillow only for rendering) so anyone can run it.

## This demo's own run (seed 7, reproducible)

```text
round 0  measured  24/384  best H19 = 0.639
round 1  measured  30/384  best G17 = 1.102
round 2  measured  36/384  best F16 = 1.146
...
round 8  measured  72/384  best F16 = 1.146   (hidden true optimum: F16 = 1.143)
```

The optimum well is found by round 2 and the remaining rounds verify it
against alternatives (including an invented decoy shoulder) — 72 of 384 wells
measured in total. Full per-round history: [`demo/results.json`](demo/results.json).

## Run it

```bash
# Core loop, no dependencies (Python ≥ 3.10):
PYTHONPATH=src python3 -m cptx_mock_demo --out demo

# Frames + GIF + captions + SFX + MP4 (Pillow; MP4 also needs ffmpeg):
pip install Pillow
python3 scripts/make_demo.py --out demo

# Tests:
python3 -m unittest discover -s tests -v
```

Options: `--rounds`, `--batch`, `--seed`. Same seed ⇒ identical run
(asserted in tests).

## Layout

| Path | What |
|---|---|
| `src/cptx_mock_demo/simulator.py` | Invented 384-well plate, response surface, noise |
| `src/cptx_mock_demo/optimizer.py` | GP + Expected Improvement + PCA, pure stdlib |
| `src/cptx_mock_demo/render.py` | Heatmap/convergence frames, captions |
| `scripts/make_demo.py` | Frames, GIF, `captions.srt`, subtle SFX `sfx.wav`, MP4 |
| `demo/` | Generated artefacts (frames, GIF, MP4, SFX, captions, results) |
| `docs/DEMO_SCRIPT.md` | Shot/caption/SFX script for the demo cut |
| `tests/` | Simulator, GP, EI, PCA, convergence + determinism |

## Limitations / status

| Aspect | Status |
|---|---|
| Synthetic simulator + GP/EI loop | Supported, tested |
| Demo media (GIF/MP4/SFX/captions) | Supported, generated |
| Real experimental data | Never — synthetic only, by design |
| Production HTS use | Not supported; teaching-scale GP |

## Honesty notes

- The demo surface is smooth and two-dimensional; real HTS surfaces are
  neither. Convergence speed here is illustrative, not a benchmark.
- The GP is teaching-scale (exact inference, fixed hyperparameters). A
  production loop needs hyperparameter fitting, batch fantasising, and
  artefact handling beyond this scope.
- The 0.92 / 384 / 0 strip describes the original project at the level
  approved for public sharing; nothing in this repo substantiates or
  reproduces it.

## Licence

MIT — see [LICENSE](LICENSE).
