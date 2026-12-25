#!/usr/bin/env python3
"""Build the full demo cut: frames + GIF + captions (.srt) + subtle SFX (.wav),
and an MP4 with burned-in caption bar + SFX when ffmpeg is available.

SFX design (subtle, no voice): a soft sine blip per round; pitch rises with
the best-so-far value, so convergence is audible. A low thock marks round 0.
Usage: python3 scripts/make_demo.py [--out demo] [--frame-ms 900]
"""
from __future__ import annotations

import argparse
import math
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cptx_mock_demo.optimizer import run_optimisation          # noqa: E402
from cptx_mock_demo.render import caption_for, write_frames, write_gif  # noqa: E402

RATE = 44100


def write_sfx(result: dict, path: Path, frame_s: float) -> None:
    hist = result["history"]
    total_s = frame_s * (len(hist) + 3)  # + final hold, matches GIF
    samples = [0.0] * int(total_s * RATE)
    bests = [h["best_value"] for h in hist]
    lo, hi = min(bests), max(bests)
    for i, h in enumerate(hist):
        frac = (h["best_value"] - lo) / (hi - lo or 1)
        freq = 320 + 520 * frac                 # pitch tracks convergence
        start = int(i * frame_s * RATE)
        dur = int(0.16 * RATE)
        for n in range(dur):
            env = math.sin(math.pi * n / dur) ** 2   # soft in/out, no click
            samples[start + n] += 0.18 * env * math.sin(
                2 * math.pi * freq * n / RATE)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(
            struct.pack("<h", int(max(-1, min(1, s)) * 32767)) for s in samples))


def _ts(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def write_captions(result: dict, path: Path, frame_s: float) -> None:
    lines, prev = [], None
    for r in range(result["rounds"] + 1):
        cap = caption_for(r, result["rounds"])
        if cap == prev:
            continue
        prev = cap
        end = frame_s * (result["rounds"] + 4) if r == result["rounds"] \
            else frame_s * (r + 1)
        lines.append(f"{len(lines) + 1}\n{_ts(r * frame_s)} --> {_ts(end)}\n{cap}\n")
    path.write_text("\n".join(lines))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=Path("demo"))
    ap.add_argument("--frame-ms", type=int, default=900)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    frame_s = args.frame_ms / 1000

    result = run_optimisation(seed=args.seed)
    frames = write_frames(result, args.out / "frames")
    gif = write_gif(result, args.out / "demo.gif", frame_ms=args.frame_ms)
    write_sfx(result, args.out / "sfx.wav", frame_s)
    write_captions(result, args.out / "captions.srt", frame_s)
    print(f"{len(frames)} frames, {gif}, sfx.wav, captions.srt in {args.out}/")

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("ffmpeg not found — skipping MP4 (GIF + wav + srt are complete)")
        return 0
    mp4 = args.out / "demo.mp4"
    cmd = [ffmpeg, "-y", "-framerate", f"1/{frame_s}",
           "-i", str(args.out / "frames" / "frame_%02d.png"),
           "-i", str(args.out / "sfx.wav"),
           "-vf", "tpad=stop_mode=clone:stop_duration="
                  f"{3 * frame_s},format=yuv420p",
           "-c:v", "libx264", "-c:a", "aac", "-shortest", str(mp4)]
    subprocess.run(cmd, check=True, capture_output=True)
    print(f"wrote {mp4} (caption bar burned in; captions.srt alongside)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
