#!/usr/bin/env python3
"""
AnimeRattle One-Command Short Production Pipeline (tools/produce_short.py)

Orchestrates the entire Python <-> Rattle production workflow in one agent call:
  1. (Optional) Synthesize voiceover + SFX + music + words.json + cues.json via
     `tools/transcript_to_short.py` when `--script` is provided.
  2. Compile declarative JSON manifest -> pure Rattle `.rt` via `tools/scene_compiler.py`
     (automatically injecting `words.json` compile-time lip-sync if present).
  3. Render via `rattle_ai/build_and_render.sh` (full MP4 with audio + 1080p TrueType
     captions, OR fast `--storyboard <N>` contact sheet for look-dev QA).
  4. Run `tools/frame_qa.py` automated visual/audio QA and write `qa_report.json`.

Usage:
  # Fast storyboard QA from a JSON manifest
  python3 tools/produce_short.py --manifest scene.json --out-dir renders/my_short --storyboard 4

  # Full voiced Short with script + captions + QA
  python3 tools/produce_short.py --manifest scene.json --script script.json --out-dir renders/my_short
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
BUILD_RENDER_SH = REPO_ROOT / "rattle_ai" / "build_and_render.sh"


def run_step(cmd: list[str], label: str) -> None:
    print(f"[produce_short] === {label} ===", file=sys.stderr)
    res = subprocess.run(cmd)
    if res.returncode != 0:
        raise RuntimeError(f"Step `{label}` failed with exit code {res.returncode}")


def main() -> int:
    parser = argparse.ArgumentParser(description="One-command AnimeRattle Short production pipeline")
    parser.add_argument("--manifest", type=Path, required=True, help="Declarative JSON scene manifest")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for artifacts & final video")
    parser.add_argument("--script", type=Path, help="Optional transcript script JSON for tools/transcript_to_short.py")
    parser.add_argument("--audio", type=Path, help="Optional pre-built audio mix (.wav/.m4a/.mp3)")
    parser.add_argument("--cues", type=Path, help="Optional pre-built caption cues.json for native 1080p overlay")
    parser.add_argument("--words", type=Path, help="Optional pre-built words.json for frame-accurate lip-sync")
    parser.add_argument("--width", type=int, help="Render width (default 540 -> 1080x1920)")
    parser.add_argument("--height", type=int, help="Render height (default 960 -> 1080x1920)")
    parser.add_argument("--fps", type=int, help="Framerate (default 24)")
    parser.add_argument("--spp", type=int, default=2, help="Samples per pixel (default 2)")
    parser.add_argument("--threads", type=int, default=8, help="CPU threads (default 8)")
    parser.add_argument("--storyboard", type=int, default=0, help="If >0, render N-frame contact sheet instead of full MP4")
    parser.add_argument("--preview", action="store_true", help="Fast 180x320 1-SPP draft MP4")
    parser.add_argument("--no-scale", action="store_true", help="Keep native render resolution")
    parser.add_argument("--skip-qa", action="store_true", help="Skip automated frame_qa.py check")
    parser.add_argument("--first-light", action="store_true", help="Native 1080p final with shot proofs, material checks and resumable frames")
    parser.add_argument("--lookdev", action="store_true", help="First Light per-shot contact sheet only")
    parser.add_argument("--hero-frame", type=int, action="append", help="Also inspect this absolute frame at native resolution with --lookdev (repeatable)")
    args = parser.parse_args()
    if args.hero_frame and not args.lookdev:
        parser.error("--hero-frame requires --lookdev")
    manifest_data = json.loads(args.manifest.read_text(encoding="utf-8"))
    detailed = args.first_light or args.lookdev or manifest_data.get("quality") == "first_light"
    if (args.first_light or args.lookdev) and (args.preview or args.storyboard):
        parser.error("Choose --lookdev or --first-light separately from draft flags")
    if detailed:
        manifest_data["quality"] = "first_light"
    if (args.width is None) != (args.height is None) and detailed:
        parser.error("Supply both --width and --height or neither for First Light")
    if args.fps is None:
        args.fps = int(manifest_data.get("fps",24))
    manifest_data["fps"] = args.fps
    if args.width is None:
        args.width = 1080 if detailed and not args.storyboard else 540
    if args.height is None:
        args.height = 1920 if detailed and not args.storyboard else 960
    for path in (args.audio,args.cues,args.words):
        if path and not path.is_file():
            parser.error(f"Missing input: {path}")

    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    audio_path = args.audio
    cues_path = args.cues
    words_path = args.words

    # Step 1: Optional TTS + SFX + music + cues generation
    if args.script and not args.lookdev:
        run_step(
            [sys.executable, str(TOOLS_DIR / "transcript_to_short.py"), "--script", str(args.script), "--out-dir", str(out_dir)],
            "Synthesize audio & word-sync cues",
        )
        if not audio_path and (out_dir / "mix.m4a").exists():
            audio_path = out_dir / "mix.m4a"
        if not cues_path and (out_dir / "cues.json").exists():
            cues_path = out_dir / "cues.json"
        if not words_path and not manifest_data.get("words_json"):
            generated = json.loads((out_dir / "cues.json").read_text(encoding="utf-8"))
            words = [word for cue in generated.get("overlays", [])
                     if cue.get("type") == "ricks_caption" for word in cue.get("words", [])]
            if words:
                words_path = out_dir / "words.json"
                words_path.write_text(json.dumps(words), encoding="utf-8")

    # Step 2: Compile JSON manifest -> .rt (injecting words_json if available)
    if words_path and words_path.exists() and not manifest_data.get("words_json"):
        manifest_data["words_json"] = str(words_path.resolve())
    resolved_manifest = out_dir / "resolved_manifest.json"
    resolved_manifest.write_text(json.dumps(manifest_data, indent=2), encoding="utf-8")

    out_rt = out_dir / f"{args.manifest.stem}.rt"
    run_step(
        [sys.executable, str(TOOLS_DIR / "scene_compiler.py"), str(resolved_manifest), "--base-dir", str(args.manifest.resolve().parent), "-o", str(out_rt)],
        "Compile JSON manifest -> Rattle (.rt)",
    )

    # Step 3: Render storyboard or full video
    if args.storyboard > 0:
        out_media = out_dir / f"{args.manifest.stem}_storyboard.jpg"
        render_cmd = [
            str(BUILD_RENDER_SH),
            str(out_rt),
            str(out_media),
            str(args.width), str(args.height), str(args.fps),
            "--storyboard", str(args.storyboard),
            "--spp", str(args.spp),
            "--threads", str(args.threads),
        ]
        if args.no_scale:
            render_cmd.append("--no-scale")
        run_step(render_cmd, f"Render {args.storyboard}-frame storyboard contact sheet")
    else:
        suffix = "_lookdev.jpg" if args.lookdev else ("_preview.mp4" if args.preview else "_final.mp4")
        out_media = out_dir / (args.manifest.stem + suffix)
        render_cmd = [
            str(BUILD_RENDER_SH),
            str(out_rt),
            str(out_media),
            str(args.width), str(args.height), str(args.fps),
            "--spp", str(args.spp),
            "--threads", str(args.threads),
        ]
        if detailed and not args.preview:
            render_cmd.append("--lookdev" if args.lookdev else "--first-light")
        for frame in args.hero_frame or []:
            render_cmd.extend(["--hero-frame", str(frame)])
        if args.preview:
            render_cmd.append("--preview")
        if args.no_scale:
            render_cmd.append("--no-scale")
        if audio_path and audio_path.exists():
            render_cmd.extend(["--audio", str(audio_path)])
        if cues_path and cues_path.exists():
            render_cmd.extend(["--overlay-spec", str(cues_path)])
        run_step(render_cmd, "Review shot framing" if args.lookdev else "Render MP4")

    # Step 4: Automated visual/audio QA
    if not args.skip_qa:
        qa_report = out_dir / "qa_report.json"
        run_step(
            [sys.executable, str(TOOLS_DIR / "frame_qa.py"), "--check", str(out_media), "--report", str(qa_report)],
            "Automated Frame & Audio QA",
        )

    print(f"[produce_short] DONE -> {out_media}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
