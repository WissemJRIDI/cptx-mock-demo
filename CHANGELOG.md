# Changelog

## 0.1.0 — unreleased
- Synthetic 384-well HTS simulator (invented surface, plate bias, seeded noise).
- Pure-stdlib GP surrogate + Expected Improvement batch loop; PCA illustration.
- Demo media pipeline: frames, GIF, captions (.srt), synthesised SFX, MP4.
- Real-capture demo GIF/MP4 (live seed-7 run, generated frames, seed-42
  rerun, tests) via `scripts/record_real_demo.py`, replacing the
  generated GIF/MP4 in `demo/`.
- Unit tests + CI (tests, smoke run, media artefacts).
