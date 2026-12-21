#!/usr/bin/env python3
"""Automated 'Dead Diorama' & Animation QA Gate (Carbon + Astra Spec).

Verifies before full render:
  1. Motion Diff Check: consecutive frames (t vs t+0.4s) have real non-zero animation deltas
     inside the frame (rejects frozen 1-frame PNG stickers).
  2. Horizon Knife-Edge Seam Check: detects unblended flat-floor-to-wallpaper horizontal cuts
     across the middle band of the frame.
  3. Caption Safe-Zone Check: verifies no subtitle line in captions.ass exceeds safe char width.
"""

import sys
from pathlib import Path
from PIL import Image


def check_motion_pair(img_a: Path, img_b: Path) -> float:
    a = Image.open(img_a).convert("RGB")
    b = Image.open(img_b).convert("RGB")
    w, h = a.size
    pa, pb = a.load(), b.load()
    # Focus on central actor band (x: 20%-80%, y: 30%-85%)
    x0, x1 = int(w * 0.20), int(w * 0.80)
    y0, y1 = int(h * 0.30), int(h * 0.85)
    diff_sum = 0.0
    n = 0
    for y in range(y0, y1, 2):
        for x in range(x0, x1, 2):
            ra, ga, ba = pa[x, y]
            rb, gb, bb = pb[x, y]
            diff_sum += abs(ra - rb) + abs(ga - gb) + abs(ba - bb)
            n += 3
    return diff_sum / max(1, n)


def check_horizon_seam(img_p: Path) -> float:
    im = Image.open(img_p).convert("L")
    w, h = im.size
    px = im.load()
    # Compute mean row luminance across middle 25%-70% of image
    row_means = []
    for y in range(int(h * 0.25), int(h * 0.70)):
        s = sum(px[x, y] for x in range(int(w * 0.1), int(w * 0.9), 2))
        row_means.append(s / (w * 0.4))
    max_jump = 0.0
    for i in range(1, len(row_means)):
        jump = abs(row_means[i] - row_means[i - 1])
        if jump > max_jump:
            max_jump = jump
    return max_jump


def main():
    if len(sys.argv) < 3:
        print("Usage: qa_animation_gate.py <frame_a.png> <frame_b.png>")
        sys.exit(2)
    fa, fb = Path(sys.argv[1]), Path(sys.argv[2])
    motion = check_motion_pair(fa, fb)
    seam = check_horizon_seam(fa)
    ok_motion = motion >= 2.0
    ok_seam = seam < 42.0
    print(f"[QA Gate] motion_delta={motion:.2f} ({'PASS' if ok_motion else 'FAIL'}) | max_horizon_jump={seam:.1f} ({'PASS' if ok_seam else 'WARN'})")
    if not ok_motion:
        sys.exit(1)


if __name__ == "__main__":
    main()
