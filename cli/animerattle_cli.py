#!/usr/bin/env python3
"""AnimeRattle command line wrapper around the native renderer."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_NATIVE_BIN = REPO_ROOT / "native" / "animerattle"
NATIVE_BIN_ENV = "ANIMERATTLE_NATIVE_BIN"
FFMPEG_ENV = "ANIMERATTLE_FFMPEG"


def _positive_int(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if value < 1:
        raise ValueError(f"{name} must be >= 1, got {value}")
    return value


def load_render_config(scene_path):
    path = Path(scene_path)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise FileNotFoundError(f"scene file not found: {path}") from None
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid scene JSON in {path}: {exc}") from None
    if not isinstance(data, dict):
        raise ValueError(f"scene JSON root must be an object: {path}")
    render = data.get("render")
    if render is None:
        raise ValueError(f"scene JSON is missing the 'render' section: {path}")
    if not isinstance(render, dict):
        raise ValueError(f"scene JSON 'render' section must be an object: {path}")
    config = {
        "width": render.get("width", 640),
        "height": render.get("height", 360),
        "fps": render.get("fps", 24),
        "frames": render.get("frames", 1),
    }
    return {
        key: _positive_int(value, f"render.{key}")
        for key, value in config.items()
    }


def raw_frame_to_ppm(frame, width, height):
    width = _positive_int(width, "width")
    height = _positive_int(height, "height")
    frame = bytes(frame)
    expected = width * height * 3
    if len(frame) != expected:
        raise ValueError(
            f"expected {expected} RGB24 bytes for {width}x{height}, got {len(frame)}"
        )
    header = f"P6\n{width} {height}\n255\n".encode("ascii")
    return header + frame


def build_mp4_command(out_path, width, height, fps, frames=None, ffmpeg="ffmpeg"):
    width = _positive_int(width, "width")
    height = _positive_int(height, "height")
    fps = _positive_int(fps, "fps")
    command = [
        str(ffmpeg),
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-video_size",
        f"{width}x{height}",
        "-framerate",
        str(fps),
        "-i",
        "pipe:0",
    ]
    if frames is not None:
        frames = _positive_int(frames, "frames")
        command.extend(["-frames:v", str(frames)])
    command.extend(
        [
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out_path),
        ]
    )
    return command


def build_png_command(out_path, ffmpeg="ffmpeg"):
    return [
        str(ffmpeg),
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "image2pipe",
        "-vcodec",
        "ppm",
        "-i",
        "pipe:0",
        "-frames:v",
        "1",
        str(out_path),
    ]


def _resolve_native_bin():
    configured = os.environ.get(NATIVE_BIN_ENV)
    path = Path(configured) if configured else DEFAULT_NATIVE_BIN
    if not path.exists():
        raise FileNotFoundError(
            f"native renderer not found at {path}; build {DEFAULT_NATIVE_BIN} first"
        )
    if not path.is_file():
        raise FileNotFoundError(f"native renderer path is not a file: {path}")
    if not os.access(str(path), os.X_OK):
        raise PermissionError(f"native renderer is not executable: {path}")
    return path


def _resolve_ffmpeg():
    configured = os.environ.get(FFMPEG_ENV) or "ffmpeg"
    resolved = shutil.which(configured)
    if resolved is None:
        candidate = Path(configured)
        if candidate.is_file() and os.access(str(candidate), os.X_OK):
            return str(candidate)
        raise FileNotFoundError(
            f"ffmpeg not found ({configured!r}); install ffmpeg or set {FFMPEG_ENV}"
        )
    return resolved


def _pump_stream(source, sink, chunk_size=1 << 16):
    broken = False
    while True:
        try:
            chunk = source.read(chunk_size)
        except (OSError, ValueError):
            break
        if not chunk:
            break
        try:
            sink.write(chunk)
            sink.flush()
        except (BrokenPipeError, OSError, ValueError):
            broken = True
            break
    return not broken


def _render_mp4(scene_path, out_path, config, native_bin, ffmpeg_bin):
    command = build_mp4_command(
        out_path,
        config["width"],
        config["height"],
        config["fps"],
        frames=config["frames"],
        ffmpeg=ffmpeg_bin,
    )
    native_proc = subprocess.Popen(
        [str(native_bin), str(scene_path)],
        stdout=subprocess.PIPE,
    )
    try:
        ffmpeg_proc = subprocess.Popen(command, stdin=subprocess.PIPE)
    except Exception:
        native_proc.kill()
        native_proc.wait()
        raise
    try:
        if native_proc.stdout is None or ffmpeg_proc.stdin is None:
            raise RuntimeError("failed to create pipelines for rendering")
        try:
            _pump_stream(native_proc.stdout, ffmpeg_proc.stdin)
        finally:
            try:
                native_proc.stdout.close()
            except OSError:
                pass
            try:
                ffmpeg_proc.stdin.close()
            except (BrokenPipeError, OSError):
                pass
        native_rc = native_proc.wait()
        ffmpeg_rc = ffmpeg_proc.wait()
    except BaseException:
        for proc in (native_proc, ffmpeg_proc):
            if proc.poll() is None:
                proc.kill()
                proc.wait()
        raise
    if native_rc != 0:
        raise RuntimeError(f"native renderer exited with status {native_rc}")
    if ffmpeg_rc != 0:
        raise RuntimeError(f"ffmpeg exited with status {ffmpeg_rc}")
    output = Path(out_path)
    if not output.exists() or output.stat().st_size == 0:
        raise RuntimeError(f"ffmpeg did not produce output file: {output}")


def _render_png(scene_path, out_path, config, native_bin, ffmpeg_bin):
    width = config["width"]
    height = config["height"]
    frame_bytes = width * height * 3
    native_proc = subprocess.Popen(
        [str(native_bin), str(scene_path)],
        stdout=subprocess.PIPE,
    )
    try:
        if native_proc.stdout is None:
            raise RuntimeError("failed to create native stdout pipe")
        first = native_proc.stdout.read(3)
        if not first:
            rc = native_proc.wait()
            raise RuntimeError(
                f"native renderer produced no output (exit status {rc})"
            )
        if first[:2] == b"P6" and (len(first) < 3 or first[2:3] in b" \t\r\n"):
            remaining = native_proc.stdout.read()
            ppm_data = first + remaining
        else:
            buffer = bytearray(first)
            while len(buffer) < frame_bytes:
                chunk = native_proc.stdout.read(frame_bytes - len(buffer))
                if not chunk:
                    break
                buffer.extend(chunk)
            if len(buffer) < frame_bytes:
                rc = native_proc.wait()
                raise RuntimeError(
                    f"native renderer produced {len(buffer)} bytes, expected at least "
                    f"{frame_bytes} RGB24 bytes (exit status {rc})"
                )
            # Drain any additional frames so the renderer can exit cleanly.
            while native_proc.stdout.read(1 << 20):
                pass
            ppm_data = raw_frame_to_ppm(bytes(buffer[:frame_bytes]), width, height)
        native_proc.stdout.close()
        native_rc = native_proc.wait()
    except BaseException:
        if native_proc.poll() is None:
            native_proc.kill()
            native_proc.wait()
        raise
    if native_rc != 0:
        raise RuntimeError(f"native renderer exited with status {native_rc}")

    command = build_png_command(out_path, ffmpeg=ffmpeg_bin)
    ffmpeg_proc = subprocess.Popen(command, stdin=subprocess.PIPE)
    try:
        if ffmpeg_proc.stdin is None:
            raise RuntimeError("failed to create ffmpeg stdin pipe")
        try:
            ffmpeg_proc.stdin.write(ppm_data)
            ffmpeg_proc.stdin.close()
        except (BrokenPipeError, OSError):
            try:
                ffmpeg_proc.stdin.close()
            except OSError:
                pass
        ffmpeg_rc = ffmpeg_proc.wait()
    except BaseException:
        if ffmpeg_proc.poll() is None:
            ffmpeg_proc.kill()
            ffmpeg_proc.wait()
        raise
    if ffmpeg_rc != 0:
        raise RuntimeError(f"ffmpeg exited with status {ffmpeg_rc}")
    output = Path(out_path)
    if not output.exists() or output.stat().st_size == 0:
        raise RuntimeError(f"ffmpeg did not produce output file: {output}")


def render_scene(scene_path, out_path, *, native_bin=None, ffmpeg_bin=None):
    scene_file = Path(scene_path)
    if not scene_file.is_file():
        raise FileNotFoundError(f"scene file not found: {scene_file}")
    output = Path(out_path)
    suffix = output.suffix.lower()
    if suffix not in (".mp4", ".png"):
        raise ValueError(
            f"unsupported output format {output.suffix!r}; expected .mp4 or .png"
        )
    config = load_render_config(scene_file)
    native = _resolve_native_bin() if native_bin is None else Path(native_bin)
    if native_bin is not None:
        if not native.exists():
            raise FileNotFoundError(f"native renderer not found at {native}")
        if not os.access(str(native), os.X_OK):
            raise PermissionError(f"native renderer is not executable: {native}")
    ffmpeg = _resolve_ffmpeg() if ffmpeg_bin is None else str(ffmpeg_bin)
    output.parent.mkdir(parents=True, exist_ok=True)
    if suffix == ".mp4":
        _render_mp4(scene_file, output, config, native, ffmpeg)
    else:
        _render_png(scene_file, output, config, native, ffmpeg)
    return output


def build_parser():
    parser = argparse.ArgumentParser(
        prog="animerattle",
        description="Authoring SDK and renderer CLI for AnimeRattle",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    render_parser = subparsers.add_parser(
        "render",
        help="Render a Scene IR JSON file to MP4 or PNG",
    )
    render_parser.add_argument("scene", help="Path to Scene IR v1 JSON file")
    render_parser.add_argument(
        "--out",
        "-o",
        required=True,
        help="Output path (.mp4 for animation, .png for still)",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "render":
        try:
            render_scene(args.scene, args.out)
        except KeyboardInterrupt:
            print("animerattle: interrupted", file=sys.stderr)
            return 130
        except Exception as exc:
            print(f"animerattle: error: {exc}", file=sys.stderr)
            return 1
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
