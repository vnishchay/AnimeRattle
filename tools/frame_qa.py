#!/usr/bin/env python3
"""
AnimeRattle Automated Frame & Audio QA + Storyboard Stitcher (tools/frame_qa.py)

Capabilities:
  1. --check <image.png | video.mp4>:
     Detects common silent render failures:
       - All-black / nearly black frames (camera inside geometry / underground sun)
       - All-white / blown-out frames
       - Flat / zero-variance frames (empty sky or broken shader)
       - For MP4: checks video stream existence, duration, and audio loudness/silence
     Writes optional JSON report (`--report qa.json`) and exits non-zero on failure.
  2. --contact-sheet <out.jpg> --frames f0.png f1.png ... [--labels "0.0s" "1.0s" ...]:
     Stitches N keyframe stills into a clean labeled grid for instant agent visual QA.
"""
import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageStat


def analyze_image(img_path: Path) -> dict[str, Any]:
    im = Image.open(img_path).convert("RGB")
    stat = ImageStat.Stat(im)
    mean_rgb = [round(v, 2) for v in stat.mean]
    std_rgb = [round(v, 2) for v in stat.stddev]
    luma_mean = round(0.299 * mean_rgb[0] + 0.587 * mean_rgb[1] + 0.114 * mean_rgb[2], 2)
    luma_std = round(0.299 * std_rgb[0] + 0.587 * std_rgb[1] + 0.114 * std_rgb[2], 2)

    issues: list[str] = []
    if luma_mean < 6.0:
        issues.append(f"Frame is nearly black (mean luma={luma_mean}) — check sun direction or camera clipping")
    elif luma_mean > 250.0:
        issues.append(f"Frame is blown out white (mean luma={luma_mean}) — check light intensity")
    if luma_std < 3.5:
        issues.append(f"Frame has near-zero visual variance (stddev={luma_std}) — empty sky or stuck camera")

    return {
        "file": str(img_path),
        "width": im.width,
        "height": im.height,
        "mean_rgb": mean_rgb,
        "std_rgb": std_rgb,
        "luma_mean": luma_mean,
        "luma_std": luma_std,
        "pass": len(issues) == 0,
        "issues": issues,
    }


def analyze_video(mp4_path: Path, sample_count: int = 4) -> dict[str, Any]:
    probe = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries",
            "format=duration:stream=codec_type,width,height,avg_frame_rate,nb_frames,duration",
            "-of", "json", str(mp4_path),
        ],
        capture_output=True,
        text=True,
    )
    if probe.returncode != 0:
        return {"file": str(mp4_path), "pass": False, "issues": [f"ffprobe failed: {probe.stderr.strip()}"]}

    info = json.loads(probe.stdout)
    duration = float(info.get("format", {}).get("duration", 0.0))
    streams = info.get("streams", [])
    has_video = any(s.get("codec_type") == "video" for s in streams)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)

    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    rate = video.get("avg_frame_rate", "0/1").split("/")
    fps = float(rate[0]) / max(1.0, float(rate[-1]))
    frames = int(video["nb_frames"]) if str(video.get("nb_frames")).isdigit() else 0
    video_duration = float(video.get("duration", duration))
    issues: list[str] = []
    if not has_video or duration <= 0.0:
        issues.append("Video stream missing or zero duration")

    frame_reports: list[dict[str, Any]] = []
    if has_video and duration > 0.0:
        with tempfile.TemporaryDirectory() as td:
            for i in range(max(1, sample_count)):
                ts = (video_duration * (i + 0.5)) / max(1, sample_count)
                # Seek to an actual presentation time, including for very short clips.
                if fps > 0 and frames:
                    ts = min(int(ts * fps), frames - 1) / fps
                out_png = Path(td) / f"sample_{i}.png"
                extraction = subprocess.run(
                    ["ffmpeg", "-v", "error", "-y", "-ss", f"{math.floor(ts * 1e6) / 1e6:.6f}", "-i", str(mp4_path), "-frames:v", "1", str(out_png)],
                    check=False,
                )
                if extraction.returncode or not out_png.is_file() or not out_png.stat().st_size:
                    issues.append(f"@{ts:.3f}s: failed to extract QA frame")
                else:
                    rep = analyze_image(out_png)
                    rep["timestamp_s"] = round(ts, 2)
                    frame_reports.append(rep)
                    for iss in rep["issues"]:
                        issues.append(f"@{ts:.2f}s: {iss}")

    audio_info: dict[str, Any] = {"present": has_audio}
    if has_audio:
        vol = subprocess.run(
            ["ffmpeg", "-v", "info", "-i", str(mp4_path), "-af", "volumedetect", "-f", "null", "-"],
            capture_output=True,
            text=True,
        )
        if vol.returncode:
            issues.append("Audio analysis failed")
        for line in vol.stderr.splitlines():
            if "mean_volume:" in line:
                try:
                    mv = float(line.split("mean_volume:")[1].split("dB")[0].strip())
                    audio_info["mean_volume_db"] = mv
                    if mv < -60.0:
                        issues.append(f"Audio track is effectively silent (mean_volume={mv} dB)")
                except Exception:
                    pass

    return {
        "file": str(mp4_path),
        "duration_s": round(duration, 3),
        "has_audio": has_audio,
        "audio": audio_info,
        "frames_checked": len(frame_reports),
        "frame_reports": frame_reports,
        "pass": len(issues) == 0,
        "issues": issues,
    }


def build_contact_sheet(
    frame_paths: list[Path],
    out_path: Path,
    labels: list[str] | None = None,
    cols: int = 0,
) -> Path:
    if not frame_paths:
        raise ValueError("No frames provided for contact sheet")
    imgs = [Image.open(p).convert("RGB") for p in frame_paths]
    w, h = imgs[0].size
    n = len(imgs)
    if cols <= 0:
        cols = min(4, max(1, math.ceil(math.sqrt(n))))
    rows = math.ceil(n / cols)
    pad = 8
    header_h = 24
    sheet = Image.new("RGB", (cols * (w + pad) + pad, rows * (h + header_h + pad) + pad), (18, 20, 26))
    draw = ImageDraw.Draw(sheet)

    for idx, im in enumerate(imgs):
        r, c = divmod(idx, cols)
        x = pad + c * (w + pad)
        y = pad + r * (h + header_h + pad)
        lbl = labels[idx] if labels and idx < len(labels) else frame_paths[idx].stem
        draw.rectangle([x, y, x + w, y + header_h], fill=(32, 36, 46))
        draw.text((x + 6, y + 5), lbl, fill=(235, 240, 250))
        if im.size != (w, h):
            im = im.resize((w, h), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y + header_h))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Automated frame/audio QA & storyboard contact-sheet stitcher")
    parser.add_argument("--check", type=Path, help="Check a rendered PNG or MP4 file")
    parser.add_argument("--report", type=Path, help="Write JSON QA report to this path")
    parser.add_argument("--samples", type=int, default=4, help="Frames to sample when checking MP4")
    parser.add_argument("--contact-sheet", type=Path, help="Output path for stitched storyboard contact sheet")
    parser.add_argument("--frames", nargs="*", type=Path, help="Input PNG frames for --contact-sheet")
    parser.add_argument("--labels", nargs="*", help="Optional labels for each frame")
    parser.add_argument("--cols", type=int, default=0, help="Grid columns for contact sheet")
    args = parser.parse_args()

    if args.contact_sheet:
        out = build_contact_sheet(args.frames or [], args.contact_sheet, labels=args.labels, cols=args.cols)
        print(f"[frame_qa] wrote contact sheet -> {out}", file=sys.stderr)
        return 0

    if args.check:
        if not args.check.exists():
            print(f"[frame_qa] error: file not found: {args.check}", file=sys.stderr)
            return 2
        if args.check.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm"):
            rep = analyze_video(args.check, sample_count=args.samples)
        else:
            rep = analyze_image(args.check)

        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(rep, indent=2), encoding="utf-8")

        status = "PASS" if rep["pass"] else "FAIL"
        print(f"[frame_qa] [{status}] {args.check}", file=sys.stderr)
        for iss in rep.get("issues", []):
            print(f"  - {iss}", file=sys.stderr)
        return 0 if rep["pass"] else 1

    parser.error("Specify either --check <file> or --contact-sheet <out>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
