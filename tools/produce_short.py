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
    parser.add_argument("--width", type=int, default=540, help="Render width (default 540 -> 1080x1920)")
    parser.add_argument("--height", type=int, default=960, help="Render height (default 960 -> 1080x1920)")
    parser.add_argument("--fps", type=int, default=24, help="Framerate (default 24)")
    parser.add_argument("--spp", type=int, default=2, help="Samples per pixel (default 2)")
    parser.add_argument("--threads", type=int, default=8, help="CPU threads (default 8)")
    parser.add_argument("--storyboard", type=int, default=0, help="If >0, render N-frame contact sheet instead of full MP4")
    parser.add_argument("--preview", action="store_true", help="Fast 180x320 1-SPP draft MP4")
    parser.add_argument("--no-scale", action="store_true", help="Keep native render resolution")
    parser.add_argument("--skip-qa", action="store_true", help="Skip automated frame_qa.py check")
    args = parser.parse_args()

    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    audio_path = args.audio
    cues_path = args.cues
    words_path = args.words

    # Step 1: Optional TTS + SFX + music + cues generation
    if args.script:
        run_step(
            [sys.executable, str(TOOLS_DIR / "transcript_to_short.py"), str(args.script), str(out_dir)],
            "Synthesize audio & word-sync cues",
        )
        if not audio_path and (out_dir / "mix.wav").exists():
            audio_path = out_dir / "mix.wav"
        if not cues_path and (out_dir / "cues.json").exists():
            cues_path = out_dir / "cues.json"
        if not words_path and (out_dir / "words.json").exists():
            words_path = out_dir / "words.json"

    # Step 2: Compile JSON manifest -> .rt (injecting words_json if available)
    manifest_data = json.loads(args.manifest.read_text(encoding="utf-8"))
    if words_path and words_path.exists() and not manifest_data.get("words_json"):
        manifest_data["words_json"] = str(words_path.resolve())
    resolved_manifest = out_dir / "resolved_manifest.json"
    resolved_manifest.write_text(json.dumps(manifest_data, indent=2), encoding="utf-8")

    out_rt = out_dir / f"{args.manifest.stem}.rt"
    run_step(
        [sys.executable, str(TOOLS_DIR / "scene_compiler.py"), str(resolved_manifest), "-o", str(out_rt)],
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
        out_media = out_dir / f"{args.manifest.stem}_final.mp4"
        render_cmd = [
            str(BUILD_RENDER_SH),
            str(out_rt),
            str(out_media),
            str(args.width), str(args.height), str(args.fps),
            "--spp", str(args.spp),
            "--threads", str(args.threads),
        ]
        if args.preview:
            render_cmd.append("--preview")
        if args.no_scale:
            render_cmd.append("--no-scale")
        if audio_path and audio_path.exists():
            render_cmd.extend(["--audio", str(audio_path)])
        if cues_path and cues_path.exists():
            render_cmd.extend(["--overlay-spec", str(cues_path)])
        run_step(render_cmd, "Render final MP4")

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
