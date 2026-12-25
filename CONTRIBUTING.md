# Contributing

Small demo repo; issues and PRs welcome.

- Core (`simulator.py`, `optimizer.py`) stays pure-stdlib; Pillow is render-only.
- All data must remain synthetic and invented — never add real experimental
  data, employer code, or process details.
- Run `python3 -m unittest discover -s tests -v` before submitting.
- Regenerate demo artefacts with `python3 scripts/make_demo.py --out demo`
  if you change the loop, seed, or captions.
