#!/usr/bin/env python3
"""AnimeRattle v3.0 Native 1080x1920 TrueType Vector Typography & Motion-Graphics Compositor.

Renders razor-sharp anti-aliased TrueType title cards, glassmorphism callout pills
(with title-safe clamping & collision avoidance), karaoke word-sync captions,
animated lower-thirds, and sleek progress bars directly at native 1080x1920.

Supports:
  --self-test                                   -> renders renders/test_1080p_overlay.png
  --in-png <in> --out <out> --cues <json> --time <sec>
  --in-mp4 <in> --out <out> --cues <json>       -> FFmpeg streaming pipe at native 1080x1920
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/gnu-free/FreeSansBold.ttf",
]
FONT_CACHE = {}


def discover_font() -> str:
    for p in FONT_CANDIDATES:
        if Path(p).is_file():
            return p
    # Fallback search via fc-match
    try:
        out = subprocess.check_output(["fc-match", "-f", "%{file}", "sans:bold"], text=True).strip()
        if out and Path(out).is_file():
            return out
    except Exception:
        pass
    return ""


FONT_PATH = discover_font()


def get_font(size: int):
    if size not in FONT_CACHE:
        if FONT_PATH:
            FONT_CACHE[size] = ImageFont.truetype(FONT_PATH, size)
        else:
            FONT_CACHE[size] = ImageFont.load_default()
    return FONT_CACHE[size]


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def ease_out_cubic(x: float) -> float:
    c = clamp01(x)
    return 1.0 - (1.0 - c) ** 3


def envelope(t: float, start: float, end: float, fade_in: float = 0.25, fade_out: float = 0.22) -> float:
    if t < start or t > end:
        return 0.0
    a_in = ease_out_cubic((t - start) / max(fade_in, 1e-4))
    a_out = ease_out_cubic((end - t) / max(fade_out, 1e-4))
    return min(a_in, a_out)


def draw_text_shadow(draw, xy, text, font, fill, stroke_w=0, stroke_fill=(0, 0, 0, 220), shadow_alpha=150):
    x, y = xy
    if shadow_alpha > 0:
        draw.text((x + 3, y + 4), text, font=font, fill=(0, 0, 0, shadow_alpha))
    if stroke_w > 0:
        draw.text((x, y), text, font=font, fill=fill, stroke_width=stroke_w, stroke_fill=stroke_fill)
    else:
        draw.text((x, y), text, font=font, fill=fill)


def render_overlay_layer(w: int, h: int, cues: dict, t: float) -> Image.Image:
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")
    sx = w / 1080.0
    sy = h / 1920.0
    placed_pills = []
    duration = float(cues.get("duration", 10.0))

    for ov in cues.get("overlays", []):
        otype = ov.get("type", "")
        start = float(ov.get("start", 0.0))
        end = float(ov.get("end", duration))
        if t < start or t > end:
            continue
        alpha = envelope(t, start, end)
        if alpha <= 0.01:
            continue
        acc = ov.get("accent", [255, 190, 72])
        ar, ag, ab = int(acc[0]), int(acc[1]), int(acc[2])

        if otype == "title_card":
            title = str(ov.get("title", ""))
            subtitle = str(ov.get("subtitle", ""))
            slide = (1.0 - ease_out_cubic((t - start) / 0.35)) * 34.0 * sy
            cy = int(210 * sy + slide)
            f_title = get_font(int(72 * sx))
            f_sub = get_font(int(26 * sx))
            tb = draw.textbbox((0, 0), title, font=f_title)
            tw, th = tb[2] - tb[0], tb[3] - tb[1]
            sb = draw.textbbox((0, 0), subtitle, font=f_sub) if subtitle else (0, 0, 0, 0)
            sw, sh = sb[2] - sb[0], sb[3] - sb[1]

            pad_x, pad_y = int(46 * sx), int(26 * sy)
            bw = max(tw, sw) + pad_x * 2
            bh = th + (sh + int(28 * sy) if subtitle else 0) + pad_y * 2
            bx0 = (w - bw) // 2
            by0 = cy - bh // 2
            draw.rounded_rectangle(
                [bx0, by0, bx0 + bw, by0 + bh],
                radius=int(26 * sx),
                fill=(10, 14, 22, int(175 * alpha)),
                outline=(ar, ag, ab, int(210 * alpha)),
                width=max(2, int(3 * sx)),
            )
            # Accent top bar
            bar_w = int(bw * 0.42 * ease_out_cubic((t - start) / 0.45))
            draw.rounded_rectangle(
                [(w - bar_w) // 2, by0 + int(10 * sy), (w + bar_w) // 2, by0 + int(16 * sy)],
                radius=3,
                fill=(ar, ag, ab, int(245 * alpha)),
            )
            draw_text_shadow(
                draw, ((w - tw) // 2, by0 + pad_y + int(4 * sy)), title, f_title,
                fill=(255, 255, 255, int(255 * alpha)),
                stroke_w=max(1, int(2 * sx)), stroke_fill=(0, 0, 0, int(180 * alpha)),
                shadow_alpha=int(150 * alpha),
            )
            if subtitle:
                draw_text_shadow(
                    draw, ((w - sw) // 2, by0 + pad_y + th + int(22 * sy)), subtitle, f_sub,
                    fill=(ar, ag, ab, int(245 * alpha)),
                    shadow_alpha=int(120 * alpha),
                )

        elif otype == "pill":
            text = str(ov.get("text", ""))
            f_pill = get_font(int(34 * sx))
            tb = draw.textbbox((0, 0), text, font=f_pill)
            tw, th = tb[2] - tb[0], tb[3] - tb[1]
            pw = tw + int(56 * sx)
            ph = th + int(30 * sy)
            cx = int(float(ov.get("x", 540)) * sx)
            cy = int(float(ov.get("y", 360)) * sy)
            # Title-safe clamp
            x0 = max(int(80 * sx), min(int(1000 * sx) - pw, cx - pw // 2))
            y0 = max(int(180 * sy), min(int(1680 * sy) - ph, cy - ph // 2))
            # Bounding-box collision avoidance against already placed pills
            for px0, py0, px1, py1 in placed_pills:
                if not (x0 + pw < px0 - 12 or x0 > px1 + 12 or y0 + ph < py0 - 12 or y0 > py1 + 12):
                    y0 = min(int(1680 * sy) - ph, py1 + int(16 * sy))
            placed_pills.append((x0, y0, x0 + pw, y0 + ph))
            # Drop shadow + glass pill
            draw.rounded_rectangle(
                [x0 + 4, y0 + 6, x0 + pw + 4, y0 + ph + 6],
                radius=ph // 2,
                fill=(0, 0, 0, int(110 * alpha)),
            )
            draw.rounded_rectangle(
                [x0, y0, x0 + pw, y0 + ph],
                radius=ph // 2,
                fill=(12, 16, 26, int(185 * alpha)),
                outline=(ar, ag, ab, int(235 * alpha)),
                width=max(2, int(3 * sx)),
            )
            draw_text_shadow(
                draw, (x0 + int(28 * sx), y0 + int(12 * sy)), text, f_pill,
                fill=(248, 250, 255, int(255 * alpha)),
                shadow_alpha=int(120 * alpha),
            )

        elif otype == "caption":
            words = ov.get("words", [])
            if not words:
                continue
            hi = ov.get("highlight", [255, 208, 72])
            hr, hg, hb = int(hi[0]), int(hi[1]), int(hi[2])
            cap_sz = int(56 * sx)
            max_cap_w = int(w - 130 * sx)
            while True:
                f_cap = get_font(cap_sz)
                space_w = max(8, int(cap_sz * 0.32))
                word_boxes = []
                total_w = 0
                max_h = 0
                for wd in words:
                    txt = str(wd.get("text", ""))
                    bb = draw.textbbox((0, 0), txt, font=f_cap)
                    ww, wh = bb[2] - bb[0], bb[3] - bb[1]
                    word_boxes.append((wd, txt, ww, wh))
                    total_w += ww + space_w
                    max_h = max(max_h, wh)
                total_w = max(0, total_w - space_w)
                if total_w <= max_cap_w or cap_sz <= int(30 * sx):
                    break
                cap_sz -= 4
            cy = int(1560 * sy)
            # Soft dark backdrop pill behind caption
            pad_x, pad_y = int(34 * sx), int(20 * sy)
            draw.rounded_rectangle(
                [(w - total_w) // 2 - pad_x, cy - max_h // 2 - pad_y,
                 (w + total_w) // 2 + pad_x, cy + max_h // 2 + pad_y],
                radius=int(22 * sx),
                fill=(8, 10, 18, int(155 * alpha)),
            )
            cur_x = (w - total_w) // 2
            for wd, txt, ww, wh in word_boxes:
                ws = float(wd.get("start", start))
                we = float(wd.get("end", end))
                active = ws <= t <= we
                fill = (hr, hg, hb, int(255 * alpha)) if active else (255, 255, 255, int(242 * alpha))
                y_off = int(-5 * sy) if active else 0
                draw_text_shadow(
                    draw, (cur_x, cy - max_h // 2 + y_off), txt, f_cap,
                    fill=fill,
                    stroke_w=max(2, int(4 * sx)),
                    stroke_fill=(0, 0, 0, int(235 * alpha)),
                    shadow_alpha=int(170 * alpha),
                )
                cur_x += ww + space_w

        elif otype == "lower_third":
            title = str(ov.get("title", ""))
            subtitle = str(ov.get("subtitle", ""))
            slide = (1.0 - ease_out_cubic((t - start) / 0.35)) * (-260.0 * sx)
            f_t = get_font(int(40 * sx))
            f_s = get_font(int(26 * sx))
            tb = draw.textbbox((0, 0), title, font=f_t)
            sb = draw.textbbox((0, 0), subtitle, font=f_s) if subtitle else (0, 0, 0, 0)
            bw = max(tb[2] - tb[0], sb[2] - sb[0]) + int(76 * sx)
            bh = (tb[3] - tb[1]) + (sb[3] - sb[1] + int(16 * sy) if subtitle else 0) + int(36 * sy)
            x0 = int(76 * sx + slide)
            y0 = int(1310 * sy)
            draw.rounded_rectangle(
                [x0, y0, x0 + bw, y0 + bh],
                radius=int(16 * sx),
                fill=(10, 14, 24, int(190 * alpha)),
                outline=(ar, ag, ab, int(195 * alpha)),
                width=2,
            )
            draw.rounded_rectangle(
                [x0, y0, x0 + int(12 * sx), y0 + bh],
                radius=int(6 * sx),
                fill=(ar, ag, ab, int(250 * alpha)),
            )
            draw_text_shadow(
                draw, (x0 + int(28 * sx), y0 + int(14 * sy)), title, f_t,
                fill=(255, 255, 255, int(255 * alpha)), shadow_alpha=int(130 * alpha),
            )
            if subtitle:
                draw_text_shadow(
                    draw, (x0 + int(28 * sx), y0 + int(14 * sy) + (tb[3] - tb[1]) + int(12 * sy)),
                    subtitle, f_s,
                    fill=(ar, ag, ab, int(240 * alpha)), shadow_alpha=int(110 * alpha),
                )

        elif otype == "ricks_caption":
            # Minimal viral RicksClips-style bold white word(s) with crisp black outline, zero box
            words = ov.get("words", [])
            if words:
                active_words = [str(wd.get("text", "")) for wd in words if float(wd.get("start", start)) <= t <= float(wd.get("end", end))]
                text = " ".join(active_words) if active_words else ""
            else:
                text = str(ov.get("text", ""))
            if not text:
                continue
            f_rc = get_font(int(56 * sx))
            tb = draw.textbbox((0, 0), text, font=f_rc)
            tw, th = tb[2] - tb[0], tb[3] - tb[1]
            if tw > int(w * 0.88):
                f_rc = get_font(int(44 * sx))
                tb = draw.textbbox((0, 0), text, font=f_rc)
                tw, th = tb[2] - tb[0], tb[3] - tb[1]
            cy = int(float(ov.get("y", 1180)) * sy)
            draw_text_shadow(
                draw, ((w - tw) // 2, cy - th // 2), text, f_rc,
                fill=(255, 255, 255, int(255 * alpha)),
                stroke_w=max(3, int(7 * sx)),
                stroke_fill=(0, 0, 0, int(250 * alpha)),
                shadow_alpha=int(180 * alpha),
            )

        elif otype == "progress_bar":
            prog = clamp01((t - start) / max(end - start, 1e-4))
            bh = max(6, int(8 * sy))
            draw.rectangle([0, h - bh, w, h], fill=(10, 12, 18, 160))
            draw.rectangle([0, h - bh, int(w * prog), h], fill=(ar, ag, ab, 245))

    return layer


def composite_png(in_png: Path, out_png: Path, cues: dict, t: float):
    img = Image.open(in_png).convert("RGBA")
    ov = render_overlay_layer(img.width, img.height, cues, t)
    merged = Image.alpha_composite(img, ov).convert("RGB")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    merged.save(out_png)


def probe_video(path: Path):
    cmd = [
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate",
        "-of", "json", str(path),
    ]
    data = json.loads(subprocess.check_output(cmd, text=True))
    st = data["streams"][0]
    w, h = int(st["width"]), int(st["height"])
    num, den = st["r_frame_rate"].split("/")
    fps = float(num) / float(den)
    return w, h, fps


def composite_mp4(in_mp4: Path, out_mp4: Path, cues: dict):
    w, h, fps = probe_video(in_mp4)
    frame_bytes = w * h * 3
    dec = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", str(in_mp4), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE,
    )
    enc = subprocess.Popen(
        [
            "ffmpeg", "-v", "error", "-y", "-nostdin",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", f"{fps}", "-i", "-",
            "-i", str(in_mp4), "-map", "0:v:0", "-map", "1:a?",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart", str(out_mp4),
        ],
        stdin=subprocess.PIPE,
    )
    idx = 0
    while True:
        raw = dec.stdout.read(frame_bytes)
        if not raw or len(raw) < frame_bytes:
            break
        t = idx / fps
        frame = Image.frombytes("RGB", (w, h), raw).convert("RGBA")
        ov = render_overlay_layer(w, h, cues, t)
        merged = Image.alpha_composite(frame, ov).convert("RGB")
        enc.stdin.write(merged.tobytes())
        idx += 1
    dec.stdout.close()
    enc.stdin.close()
    dec.wait()
    enc.wait()
    if enc.returncode != 0:
        raise SystemExit(f"ffmpeg encode failed ({enc.returncode})")


def run_self_test():
    out_path = Path("/home/alfred/AnimeRattle/renders/test_1080p_overlay.png")
    bg = Image.new("RGBA", (W, H), (18, 26, 42, 255))
    cues = {
        "duration": 6.0,
        "overlays": [
            {"type": "title_card", "start": 0.0, "end": 4.0, "title": "ANIMERATTLE V3.0",
             "subtitle": "NATIVE 1080P TRUETYPE COMPOSITOR", "accent": [255, 190, 72]},
            {"type": "pill", "start": 0.0, "end": 4.0, "text": "COLLISION-FREE PILL A", "x": 540, "y": 460, "accent": [0, 225, 255]},
            {"type": "pill", "start": 0.0, "end": 4.0, "text": "COLLISION-FREE PILL B", "x": 540, "y": 470, "accent": [255, 110, 180]},
            {"type": "lower_third", "start": 0.0, "end": 4.0, "title": "SCULPTED HERO ENGINE",
             "subtitle": "A-Trous Denoised · Volumetric FX", "accent": [64, 240, 180]},
            {"type": "caption", "start": 0.0, "end": 4.0,
             "words": [{"text": "Zero", "start": 0.0, "end": 0.8}, {"text": "pixel", "start": 0.8, "end": 1.6},
                       {"text": "fonts", "start": 1.6, "end": 2.4}, {"text": "native", "start": 2.4, "end": 3.2},
                       {"text": "1080p", "start": 3.2, "end": 4.0}],
             "highlight": [255, 208, 72]},
            {"type": "progress_bar", "start": 0.0, "end": 6.0, "accent": [255, 192, 68]},
        ],
    }
    ov = render_overlay_layer(W, H, cues, 1.8)
    merged = Image.alpha_composite(bg, ov).convert("RGB")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    merged.save(out_path)
    assert out_path.is_file() and out_path.stat().st_size > 15000
    print(f"Font: {FONT_PATH}")
    print(f"Saved: {out_path} ({out_path.stat().st_size} bytes)")
    print("NATIVE_1080P_OVERLAY_PASS")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--in-png", type=Path)
    ap.add_argument("--in-mp4", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--cues", type=Path)
    ap.add_argument("--time", type=float, default=0.0)
    args = ap.parse_args()
    if args.self_test:
        run_self_test()
        return
    cues = json.loads(args.cues.read_text())
    if args.in_png:
        composite_png(args.in_png, args.out, cues, args.time)
    elif args.in_mp4:
        composite_mp4(args.in_mp4, args.out, cues)
    else:
        raise SystemExit("Provide --self-test, --in-png, or --in-mp4")


if __name__ == "__main__":
    main()
