"""CLI: run the mock optimisation, optionally render frames/GIF."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .optimizer import run_optimisation


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="cptx-mock-demo",
                                description=__doc__)
    p.add_argument("--rounds", type=int, default=8)
    p.add_argument("--batch", type=int, default=6)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--out", type=Path, default=Path("demo"),
                   help="output directory for results.json (+ media)")
    p.add_argument("--media", action="store_true",
                   help="also render frames + GIF (requires Pillow)")
    args = p.parse_args(argv)

    result = run_optimisation(rounds=args.rounds, batch=args.batch,
                              seed=args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    for h in result["history"]:
        print(f"round {h['round']:>2}  measured {h['measured_total']:>3}/384"
              f"  best {h['best_well']} = {h['best_value']:.3f}")
    print(f"hidden true optimum {result['true_optimum_well']} = "
          f"{result['true_optimum_value']:.3f}; measured "
          f"{result['measured_total']}/384 wells, 0 manual interventions")
    if args.media:
        from .render import write_frames, write_gif
        frames = write_frames(result, args.out / "frames")
        gif = write_gif(result, args.out / "demo.gif")
        print(f"wrote {len(frames)} frames + {gif}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
