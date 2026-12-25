"""Render demo frames: plate heatmap + convergence curve + caption bar.

Requires Pillow (the only non-stdlib dependency, demo extra only).
Frames are plain PNGs; GIF assembly also uses Pillow. No gradients in UI
chrome; the heatmap itself is a data colormap (viridis-like stops).
"""
from __future__ import annotations

from pathlib import Path

from .simulator import COLS, ROWS, plate

# Viridis-like stops (data encoding, not decoration).
_STOPS = [(68, 1, 84), (59, 82, 139), (33, 145, 140), (94, 201, 98),
          (253, 231, 37)]
BG, PANEL, INK, MUTED, ACCENT = (16, 18, 24), (26, 30, 40), (238, 240, 244), \
    (150, 158, 172), (94, 201, 98)
W, H = 1280, 720


def _colour(t: float) -> tuple[int, int, int]:
    t = min(max(t, 0.0), 1.0) * (len(_STOPS) - 1)
    i = min(int(t), len(_STOPS) - 2)
    f = t - i
    a, b = _STOPS[i], _STOPS[i + 1]
    return tuple(round(a[c] + f * (b[c] - a[c])) for c in range(3))


def _font(size: int):
    from PIL import ImageFont
    for name in ("DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_frame(result: dict, upto_round: int, caption: str):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((48, 36), "Mock HTS optimiser — synthetic data only",
           font=_font(30), fill=INK)
    hist = result["history"][: upto_round + 1]
    cur = hist[-1]
    d.text((48, 78),
           f"Round {cur['round']}  ·  {cur['measured_total']} / 384 wells "
           f"measured  ·  best {cur['best_well']} = {cur['best_value']:.3f}",
           font=_font(20), fill=MUTED)

    measured = set()
    for h in hist:
        measured.update(h["chosen"])
    predicted = result.get("predicted_by_round", [result["predicted"]])[
        min(upto_round, len(result.get("predicted_by_round", [1])) - 1)]
    lo = min(result["predicted"].values())
    hi = max(result["predicted"].values())
    x0, y0, cell, gap = 48, 132, 26, 3
    for w in plate():
        t = (predicted[w.label] - lo) / (hi - lo or 1)
        cx, cy = x0 + w.col * (cell + gap), y0 + w.row * (cell + gap)
        fill = _colour(t) if w.label in measured else \
            tuple(int(c * 0.35) for c in _colour(t))
        d.rounded_rectangle([cx, cy, cx + cell, cy + cell], 7, fill=fill)
        if w.label == cur["best_well"]:
            d.rounded_rectangle([cx - 2, cy - 2, cx + cell + 2, cy + cell + 2],
                                9, outline=ACCENT, width=3)
    d.text((x0, y0 + ROWS * (cell + gap) + 10),
           "Bright = measured · dim = GP prediction · ring = best so far",
           font=_font(17), fill=MUTED)

    # Convergence panel (right).
    px, py, pw, ph = 880, 132, 352, 464
    d.rounded_rectangle([px, py, px + pw, py + ph], 14, fill=PANEL)
    d.text((px + 20, py + 16), "Best value so far", font=_font(19), fill=INK)
    vals = [h["best_value"] for h in result["history"]]
    vlo, vhi = min(vals) - 0.05, max(vals) + 0.05
    pts = []
    for i, h in enumerate(hist):
        fx = px + 24 + (pw - 48) * i / max(len(vals) - 1, 1)
        fy = py + ph - 40 - (ph - 110) * (h["best_value"] - vlo) / (vhi - vlo)
        pts.append((fx, fy))
    if len(pts) > 1:
        d.line(pts, fill=ACCENT, width=3)
    for p in pts:
        d.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], fill=ACCENT)
    d.text((px + 20, py + ph - 34),
           f"true optimum (hidden) = {result['true_optimum_value']:.3f}",
           font=_font(16), fill=MUTED)

    # Caption bar.
    d.rectangle([0, H - 64, W, H], fill=(0, 0, 0))
    tw = d.textlength(caption, font=_font(22))
    d.text(((W - tw) / 2, H - 46), caption, font=_font(22), fill=INK)
    return img


CAPTIONS = [
    "A 384-well plate. Every value here is synthetic.",
    "Round 0: a space-filling design samples the plate.",
    "A Gaussian-process surrogate models response + uncertainty.",
    "Expected Improvement picks the next batch of wells.",
    "Explore where uncertain, exploit where promising.",
    "The optimum region is found early — then verified.",
    "The decoy shoulder is sampled, then abandoned.",
    "A fraction measured, with no human steering each round.",
    "Mock demo of the concept — no employer code or data.",
]


def caption_for(round_no: int, total_rounds: int) -> str:
    if total_rounds <= 0:
        return CAPTIONS[0]
    idx = round(round_no * (len(CAPTIONS) - 1) / total_rounds)
    return CAPTIONS[min(idx, len(CAPTIONS) - 1)]


def write_frames(result: dict, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    total = result["rounds"]
    for r in range(total + 1):
        frame = render_frame(result, r, caption_for(r, total))
        p = out_dir / f"frame_{r:02d}.png"
        frame.save(p)
        paths.append(p)
    return paths


def write_gif(result: dict, out_path: Path, frame_ms: int = 700) -> Path:
    frames = [render_frame(result, r, caption_for(r, result["rounds"]))
              for r in range(result["rounds"] + 1)]
    frames += [frames[-1]] * 3  # hold the final frame
    out_path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(out_path, save_all=True, append_images=frames[1:],
                   duration=frame_ms, loop=0)
    return out_path
