#!/usr/bin/env python3
"""Measure exact palettes, lighting direction, horizon ratio & contrast from reference keyframes
so AnimeRattle scenes replicate reference stills with zero eyeballing.
Also stitches side-by-side Reference vs AnimeRattle GPU Parity Boards.
"""

import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw


def srgb_to_lin(c: float) -> float:
    return (c / 255.0) ** 2.2


def avg_rgb(px, w: int, y0: int, y1: int, x0: int = 0, x1: int = -1):
    if x1 < 0:
        x1 = w
    sr = sg = sb = 0.0
    n = 0
    for y in range(max(0, y0), max(y0 + 1, y1)):
        for x in range(max(0, x0), max(x0 + 1, x1)):
            r, g, b = px[x, y][:3]
            sr += r
            sg += g
            sb += b
            n += 1
    if n == 0:
        return (0.0, 0.0, 0.0)
    return (round(srgb_to_lin(sr / n), 3), round(srgb_to_lin(sg / n), 3), round(srgb_to_lin(sb / n), 3))


def analyze_ref(path: Path) -> dict:
    im = Image.open(path).convert("RGB").resize((180, 320), Image.LANCZOS)
    w, h = im.size
    px = im.load()

    # Estimate horizon by max vertical luminance/color gradient in upper 65%
    row_avgs = []
    for y in range(h):
        sr = sg = sb = 0.0
        for x in range(w):
            r, g, b = px[x, y]
            sr += r; sg += g; sb += b
        row_avgs.append((sr / w, sg / w, sb / w))

    best_y, best_grad = int(h * 0.45), -1.0
    for y in range(int(h * 0.18), int(h * 0.68)):
        a, b = row_avgs[y - 3], row_avgs[y + 3]
        g = abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])
        if g > best_grad:
            best_grad, best_y = g, y

    sky_top = avg_rgb(px, w, 0, int(h * 0.14))
    horizon = avg_rgb(px, w, max(0, best_y - 12), min(h, best_y + 6))
    ground = avg_rgb(px, w, int(h * 0.72), int(h * 0.96))

    # Left vs right lit asymmetry for sun/key direction
    left_luma = sum(avg_rgb(px, w, int(h * 0.2), int(h * 0.8), 0, w // 2))
    right_luma = sum(avg_rgb(px, w, int(h * 0.2), int(h * 0.8), w // 2, w))
    light_side = "left" if left_luma > right_luma * 1.06 else ("right" if right_luma > left_luma * 1.06 else "center/front")

    # Shadow & highlight bands
    lumas = []
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            r, g, b = px[x, y]
            l = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
            lumas.append((l, r, g, b))
    lumas.sort(key=lambda t: t[0])
    n = len(lumas)
    sh = lumas[int(n * 0.08):int(n * 0.22)]
    hi = lumas[int(n * 0.88):int(n * 0.98)]
    shadow_rgb = tuple(round(srgb_to_lin(sum(t[i] for t in sh) / max(1, len(sh))), 3) for i in (1, 2, 3))
    key_rgb = tuple(round(srgb_to_lin(sum(t[i] for t in hi) / max(1, len(hi))), 3) for i in (1, 2, 3))
    mean_luma = round(sum(t[0] for t in lumas) / max(1, n), 3)

    return {
        "file": str(path),
        "horizon_y_ratio": round(best_y / h, 3),
        "light_side": light_side,
        "mean_luma": mean_luma,
        "sky_top_lin": sky_top,
        "horizon_lin": horizon,
        "ground_lin": ground,
        "shadow_lin": shadow_rgb,
        "key_light_lin": key_rgb,
    }


def make_parity_board(pairs: list[tuple[str, Path, Path]], out_path: Path):
    """Build side-by-side Reference (Left) vs AnimeRattle GPU Render (Right) comparison board."""
    tw, th = 360, 640
    cols = 2  # 2 pairs wide (4 tiles per row)
    rows = (len(pairs) + cols - 1) // cols
    sheet = Image.new("RGB", (tw * 2 * cols + 24 * (cols - 1), th * rows + 40 * rows), (12, 14, 20))
    draw = ImageDraw.Draw(sheet)
    for idx, (label, ref_p, ren_p) in enumerate(pairs):
        r = idx // cols
        c = idx % cols
        x0 = c * (tw * 2 + 24)
        y0 = r * (th + 40)
        ref_im = Image.open(ref_p).convert("RGB").resize((tw, th), Image.LANCZOS)
        ren_im = Image.open(ren_p).convert("RGB").resize((tw, th), Image.LANCZOS)
        sheet.paste(ref_im, (x0, y0 + 30))
        sheet.paste(ren_im, (x0 + tw, y0 + 30))
        draw.rectangle([x0, y0, x0 + tw * 2, y0 + 30], fill=(18, 24, 36))
        draw.text((x0 + 10, y0 + 8), f"REF: {label}", fill=(125, 211, 252))
        draw.text((x0 + tw + 10, y0 + 8), f"ANIMERATTLE GPU: {label}", fill=(134, 239, 172))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    print(f"[Parity] Saved {out_path} ({sheet.size})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("images", nargs="+")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    specs = [analyze_ref(Path(p)) for p in args.images]
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(specs, indent=2))
    print(json.dumps(specs, indent=2))


if __name__ == "__main__":
    main()
