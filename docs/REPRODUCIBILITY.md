# Reproducibility

- Python >= 3.10; core loop has zero dependencies.
- Demo media: `pip install -r requirements-demo.txt` (Pillow), ffmpeg for MP4.
- Fixed seed: `--seed 7` (default demo run). Same seed => identical run,
  asserted in tests.
- Regenerate everything: `python3 scripts/make_demo.py --out demo`
- Tests: `python3 -m unittest discover -s tests -v`
- Per-round history: `demo/results.json`.
