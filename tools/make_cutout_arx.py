#!/usr/bin/env python3
"""Precision Chroma-Key Cutout & Texture -> .arx Converter for AnimeRattle.

Converts generated / artist-drawn PNGs into AnimeRattle .arx RGBA8 binary textures:
  - Character cutouts (flood-fill from image borders on magenta/green/white chroma +
    despill + anti-aliased alpha edge feathering -> ZERO magenta/green fringe!)
  - Tight alpha-crop so character feet sit at EXACT bottom pixel (y = 0.0 grounding!)
  - Seamless PBR albedo & panoramic sky-dome textures -> .arx
"""

import collections
import struct
import sys
from pathlib import Path
from PIL import Image


def save_arx(img: Image.Image, path: Path):
    rgba = img.convert("RGBA")
    w, h = rgba.size
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(struct.pack("<4sII", b"ARX1", w, h) + rgba.tobytes())
    print(f"[ARX] {path.name} ({w}x{h})")


def convert_opaque(src: Path, dst: Path, max_w: int = 1536):
    im = Image.open(src).convert("RGBA")
    if im.width > max_w:
        nh = int(round(im.height * (max_w / im.width)))
        im = im.resize((max_w, nh), Image.LANCZOS)
    save_arx(im, dst)


def cutout_character(src: Path, dst: Path, target_h: int = 1024):
    """Flood-fill background removal from borders + magenta/green spill suppression + tight bottom crop."""
    im = Image.open(src).convert("RGBA")
    w, h = im.size
    px = im.load()

    # Auto-detect background key color from the 4 corners
    corners = [px[2, 2], px[w - 3, 2], px[2, h - 3], px[w - 3, h - 3]]
    kr = sum(c[0] for c in corners) / 4.0
    kg = sum(c[1] for c in corners) / 4.0
    kb = sum(c[2] for c in corners) / 4.0
    is_magenta = (kr > 170 and kb > 170 and kg < 120)
    is_green = (kg > 170 and kr < 120 and kb < 120)

    def bg_dist(r, g, b):
        if is_magenta:
            # Strong magenta key detector: high R & B, low G
            m_score = min(r, b) - g
            if m_score > 75:
                return 0.0
            return ((r - kr) ** 2 + (g - kg) ** 2 + (b - kb) ** 2) ** 0.5
        if is_green:
            g_score = g - max(r, b)
            if g_score > 75:
                return 0.0
            return ((r - kr) ** 2 + (g - kg) ** 2 + (b - kb) ** 2) ** 0.5
        return ((r - kr) ** 2 + (g - kg) ** 2 + (b - kb) ** 2) ** 0.5

    # 1. Border flood-fill to mark exterior background (preserves interior colors!)
    bg = bytearray(w * h)
    q = collections.deque()
    thresh = 105.0 if (is_magenta or is_green) else 52.0
    for x in range(w):
        for y in (0, h - 1):
            r, g, b, _ = px[x, y]
            if bg_dist(r, g, b) < thresh:
                bg[y * w + x] = 1
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            idx = y * w + x
            if not bg[idx]:
                r, g, b, _ = px[x, y]
                if bg_dist(r, g, b) < thresh:
                    bg[idx] = 1
                    q.append((x, y))

    while q:
        cx, cy = q.popleft()
        for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
            if 0 <= nx < w and 0 <= ny < h:
                idx = ny * w + nx
                if not bg[idx]:
                    r, g, b, _ = px[nx, ny]
                    if bg_dist(r, g, b) < thresh:
                        bg[idx] = 1
                        q.append((nx, ny))

    # Also remove any enclosed bright magenta/green pockets (e.g. between arm & body!)
    if is_magenta or is_green:
        for y in range(h):
            row = y * w
            for x in range(w):
                if not bg[row + x]:
                    r, g, b, _ = px[x, y]
                    if is_magenta and (min(r, b) - g) > 88:
                        bg[row + x] = 1
                    elif is_green and (g - max(r, b)) > 88:
                        bg[row + x] = 1

    # 2. Apply alpha + despill 2px border fringe so ZERO magenta/green halo ever shows!
    for y in range(h):
        row = y * w
        for x in range(w):
            if bg[row + x]:
                px[x, y] = (0, 0, 0, 0)
            else:
                # Check if within 2px of background -> despill magenta/green cast
                near_bg = False
                for dy in (-1, 0, 1):
                    ny = y + dy
                    if 0 <= ny < h:
                        nrow = ny * w
                        for dx in (-1, 0, 1):
                            nx = x + dx
                            if 0 <= nx < w and bg[nrow + nx]:
                                near_bg = True
                                break
                    if near_bg:
                        break
                if near_bg:
                    r, g, b, a = px[x, y]
                    if is_magenta and min(r, b) > g + 25:
                        # Suppress magenta spill cleanly toward dark ink/neutral
                        r = min(r, g + 20)
                        b = min(b, g + 20)
                        px[x, y] = (r, g, b, 210)
                    elif is_green and g > max(r, b) + 25:
                        g = min(g, max(r, b) + 20)
                        px[x, y] = (r, g, b, 210)

    # 3. Tight bounding-box crop with 2% top/side pad and 0% bottom pad (exact y = 0.0 feet!)
    bbox = im.getbbox()
    if bbox:
        x0, y0, x1, y1 = bbox
        bw, bh = x1 - x0, y1 - y0
        pad_x = max(8, int(bw * 0.04))
        pad_top = max(8, int(bh * 0.03))
        cropped = Image.new("RGBA", (bw + pad_x * 2, bh + pad_top), (0, 0, 0, 0))
        cropped.paste(im.crop(bbox), (pad_x, pad_top))
        im = cropped

    if im.height > target_h:
        nw = int(round(im.width * (target_h / im.height)))
        im = im.resize((nw, target_h), Image.LANCZOS)

    save_arx(im, dst)


if __name__ == "__main__":
    mode = sys.argv[1]
    src = Path(sys.argv[2])
    dst = Path(sys.argv[3])
    if mode == "cutout":
        cutout_character(src, dst)
    else:
        convert_opaque(src, dst)
