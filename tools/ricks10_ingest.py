#!/usr/bin/env python3
"""
Download reference 480p videos, auto-subtitles (.vtt -> clean transcript),
and 8-panel reference contact sheets for all 10 @ricksclips3000 Shorts.
"""
import concurrent.futures
import json
import re
import subprocess
from pathlib import Path

BASE = Path("/home/alfred/AnimeRattle/benchmarks/ricksclips10")


def parse_clean_vtt(vtt_path: Path) -> str:
    if not vtt_path.exists():
        return ""
    lines = vtt_path.read_text(encoding="utf-8", errors="replace").splitlines()
    out = []
    seen = set()
    for ln in lines:
        s = re.sub(r"<[^>]+>", "", ln).strip()
        if not s or s.startswith("WEBVTT") or s.startswith("Kind:") or s.startswith("Language:") or "-->" in s:
            continue
        if s not in seen:
            seen.add(s)
            out.append(s)
    return " ".join(out)


def probe_duration(mp4: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(mp4)],
        capture_output=True, text=True,
    )
    try:
        return round(float(r.stdout.strip()), 2)
    except Exception:
        return 30.0


def ingest_one(item):
    idx = item["idx"]
    vid = item["id"]
    sdir = BASE / f"short_{idx:02d}_{vid}"
    sdir.mkdir(parents=True, exist_ok=True)
    ref_mp4 = sdir / "ref.mp4"
    ref_sheet = sdir / "ref_sheet.jpg"

    if not ref_mp4.exists():
        cmd = [
            "uvx", "yt-dlp",
            "--js-runtimes", "node",
            "--remote-components", "ejs:github",
            "-f", "134+bestaudio/135+bestaudio/best[width<=480]/best",
            "--merge-output-format", "mp4",
            "-o", str(sdir / "ref.%(ext)s"),
            item["url"],
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Find downloaded video (might be mp4 or webm/mkv)
    vids = list(sdir.glob("ref.mp4")) + list(sdir.glob("ref.webm")) + list(sdir.glob("ref.mkv"))
    dur = 0.0
    if vids:
        vfile = vids[0]
        if vfile != ref_mp4:
            subprocess.run(["ffmpeg", "-y", "-i", str(vfile), "-c:v", "libx264", "-crf", "26", "-c:a", "aac", str(ref_mp4)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        dur = probe_duration(ref_mp4)
        # Extract 8 evenly spaced frames into a 4x2 contact sheet for side-by-side critic!
        fps_sample = max(0.08, 8.0 / max(1.0, dur))
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(ref_mp4), "-vf", f"fps={fps_sample:.4f},scale=270:480,tile=4x2", "-frames:v", "1", "-q:v", "3", str(ref_sheet)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

    vtts = list(sdir.glob("*.vtt"))
    transcript = parse_clean_vtt(vtts[0]) if vtts else ""
    (sdir / "transcript.txt").write_text(transcript, encoding="utf-8")

    return {
        **item,
        "dir": str(sdir),
        "duration": dur,
        "has_video": ref_mp4.exists(),
        "has_sheet": ref_sheet.exists(),
        "transcript_words": len(transcript.split()),
        "transcript_preview": transcript[:140],
    }


def main():
    items = json.loads((BASE / "manifest.json").read_text(encoding="utf-8"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        results = list(ex.map(ingest_one, items))
    (BASE / "manifest.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    for r in results:
        print(f"#{r['idx']:02d} [{r['id']}] dur={r['duration']:5.1f}s sheet={r['has_sheet']} words={r['transcript_words']:3d} — {r['title']}")


if __name__ == "__main__":
    main()
