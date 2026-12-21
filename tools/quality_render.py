"""Native First Light look development and resumable final renders."""

import argparse
import concurrent.futures
import itertools
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from frame_qa import analyze_image, build_contact_sheet
from PIL import Image, ImageChops, ImageStat
from production_assets import fingerprint, inspect_assets
from scene_lint import lint_file
from shot_diagnostics import diagnose_shot


def timeline(source, fps):
    code = re.sub(r"(?m)//.*$", "", source)
    match = re.search(r"\bMOVIE_FRAMES\s*(?::\s*usize)?\s*=\s*([0-9_]+)\s*;", code)
    if not match:
        match = re.search(r"\brender_movie(?:_with_overlay)?\(\s*([0-9_]+)\s*,", code)
    if not match or int(match[1]) <= 0:
        raise ValueError("Define a positive literal MOVIE_FRAMES for First Light")
    count = int(match[1])
    starts = {0, count}
    for time in re.findall(r"//\s*@shot-start\s+([.0-9]+)", source):
        n = math.ceil(float(time) * fps - 1e-7)
        if 0 < n < count:
            starts.add(n)
    cuts = sorted(starts)
    return count, list(itertools.pairwise(cuts))


def samples(a, b, extra):
    length = b - a
    indices = {a, b - 1, (a + b - 1) // 2}
    if length >= 10:
        indices.update((a + length // 4, a + 3 * length // 4))
    return sorted(indices | {n for n in extra if a <= n < b})


GPU_BIN = Path(__file__).resolve().parent.parent / "native" / "gpu" / "ar_gpu_render"


def raw(binary, n, w, h, fps, spp, use_gpu=False):
    env = dict(
        os.environ,
        AR_WIDTH=str(w),
        AR_HEIGHT=str(h),
        AR_FPS=str(fps),
        AR_SPP=str(spp),
        AR_FRAME=str(n),
        AR_THREADS="1",
        AR_STRIDE="1",
        AR_PREVIEW="0",
    )
    if use_gpu and GPU_BIN.is_file():
        env["AR_GPU_DUMP"] = "1"
        p1 = subprocess.Popen([binary], env=env, stdout=subprocess.PIPE)
        p2 = subprocess.Popen([str(GPU_BIN)], stdin=p1.stdout, stdout=subprocess.PIPE)
        p1.stdout.close()
        data, _ = p2.communicate()
        rc1 = p1.wait()
        if rc1 != 0 or p2.returncode != 0:
            raise RuntimeError(f"GPU frame {n} failed (rc1={rc1}, rc2={p2.returncode})")
    else:
        data = subprocess.check_output([binary], env=env)
    if len(data) != 3 * w * h:
        raise ValueError(f"Frame {n}: expected {w * h * 3} bytes, got {len(data)}")
    return data


def hero_proof(args, n):
    """Keep native, caption-free pixels for checking the mesh and surface detail."""
    spp = max(8, args.spp)
    data = raw(args.binary, n, args.width, args.height, args.fps, spp, use_gpu=args.gpu)
    path = args.board.with_suffix(f".hero-{n:06d}.png")
    image = Image.frombytes("RGB", (args.width, args.height), data)
    image.save(path)
    print(f"[hero] frame {n} at {spp} spp: {path}", file=sys.stderr)
    return {
        "frame": n,
        "file": path.name,
        "spp": spp,
        "issues": analyze_image(path)["issues"],
    }


def review(args, shots, extra, report):
    w, h = round(args.width / 4), round(args.height / 4)
    cues = None
    if args.cues:
        from native_1080p_overlay import render_overlay_layer

        cues = json.loads(args.cues.read_text())
    with tempfile.TemporaryDirectory() as tmp:
        paths, labels = [], []
        for shot, (a, b) in enumerate(shots):
            previous = None
            motion = []
            clean_frames = []
            indices = samples(a, b, extra)
            for n in indices:
                image = Image.frombytes(
                    "RGB", (w, h), raw(args.binary, n, w, h, args.fps, 2, use_gpu=args.gpu)
                )
                if previous is not None:
                    diff = ImageChops.difference(image, previous).convert("L")
                    motion.append(round(ImageStat.Stat(diff).mean[0], 3))
                previous = image
                clean_frames.append(image)
                png = Path(tmp) / f"{n}.png"
                if cues:
                    overlay = render_overlay_layer(w, h, cues, n / args.fps)
                    image = Image.alpha_composite(
                        image.convert("RGBA"), overlay
                    ).convert("RGB")
                image.save(png)
                checks = analyze_image(png)
                for issue in checks["issues"]:
                    report["warnings"].append(f"Frame {n}: {issue}")
                paths.append(png)
                labels.append(f"Shot {shot + 1}   f{n}   {n / args.fps:.2f}s")
            if motion and max(motion) < 0.5:
                report["warnings"].append(
                    f"Shot {shot + 1}: almost static. Check acting or confirm intentional hold."
                )
            diagnostics = diagnose_shot(clean_frames)
            report["warnings"].extend(
                f"Shot {shot + 1}: {warning}" for warning in diagnostics["warnings"]
            )
            report["shots"].append({"frames": indices, "motion": motion, **diagnostics})
        # Balance the last row, e.g. six poses should occupy a 3 x 2 sheet.
        rows = math.ceil(len(paths) / 5)
        columns = math.ceil(len(paths) / rows)
        build_contact_sheet(paths, args.board, labels, columns)


def cached_frame(binary, folder, n, w, h, fps, spp):
    frame = folder / f"{n:07d}.png"
    if frame.exists():
        try:
            with Image.open(frame) as im:
                if im.size == (w, h) and im.mode == "RGB":
                    im.load()
                    return im.tobytes()
        except (OSError, ValueError):
            pass
    data = raw(binary, n, w, h, fps, spp)
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as out:
        Image.frombytes("RGB", (w, h), data).save(out, format="PNG", compress_level=1)
    os.replace(out.name, frame)
    return data


def encode(args, count, cache):
    cache.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{args.width}x{args.height}",
        "-r",
        str(args.fps),
        "-i",
        "-",
    ]
    if args.audio:
        cmd.extend(
            [
                "-i",
                args.audio,
                "-map",
                "0:v",
                "-map",
                "1:a:0",
                "-af",
                "apad",
                "-t",
                str(count / args.fps),
                "-c:a",
                "aac",
                "-b:a",
                "192k",
            ]
        )
    cmd.extend(
        [
            "-vf",
            "setsar=1",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            args.output,
        ]
    )

    if args.gpu and GPU_BIN.is_file():
        # Continuous single-pipeline GPU stream (compiles OpenCL kernel & uploads static OBJs/textures ONCE!)
        env = dict(
            os.environ,
            AR_WIDTH=str(args.width),
            AR_HEIGHT=str(args.height),
            AR_FPS=str(args.fps),
            AR_SPP=str(args.spp),
            AR_FRAME="-1",
            AR_THREADS="1",
            AR_STRIDE="1",
            AR_PREVIEW="0",
            AR_GPU_DUMP="1",
        )
        p_scene = subprocess.Popen([args.binary], env=env, stdout=subprocess.PIPE)
        p_gpu = subprocess.Popen([str(GPU_BIN)], stdin=p_scene.stdout, stdout=subprocess.PIPE)
        p_scene.stdout.close()
        mux = subprocess.Popen(cmd, stdin=p_gpu.stdout)
        p_gpu.stdout.close()
        rc_mux = mux.wait()
        rc_gpu = p_gpu.wait()
        rc_scene = p_scene.wait()
        if rc_mux or rc_gpu or rc_scene:
            raise RuntimeError(f"GPU MP4 encode failed (scene={rc_scene}, gpu={rc_gpu}, ffmpeg={rc_mux})")
        return

    def render(n):
        return cached_frame(
            args.binary, cache, n, args.width, args.height, args.fps, args.spp
        )

    with (
        subprocess.Popen(cmd, stdin=subprocess.PIPE) as mux,
        concurrent.futures.ThreadPoolExecutor(args.threads) as pool,
    ):
        # Bound in-flight RGB buffers independently of movie length.
        for start in range(0, count, args.threads):
            end = min(start + args.threads, count)
            for buf in pool.map(render, range(start, end)):
                mux.stdin.write(buf)
            print(f"[native] {end}/{count}", file=sys.stderr)
        mux.stdin.close()
        if mux.wait():
            raise RuntimeError(
                "MP4 encoding failed. Completed frame checkpoints retained."
            )


def main():
    p = argparse.ArgumentParser()
    for name in ("binary", "scene", "output", "board"):
        p.add_argument(name, type=Path)
    for name in ("width", "height", "fps", "spp", "threads"):
        p.add_argument(name, type=int)
    p.add_argument("--audio", type=Path)
    p.add_argument("--cues", type=Path)
    p.add_argument("--proof-only", action="store_true")
    p.add_argument("--gpu", action="store_true")
    p.add_argument("--hero-frame", action="append", type=int, default=[])
    p.add_argument("--still", type=int, default=-1)
    args = p.parse_args()
    if min(args.width, args.height, args.fps, args.spp, args.threads) < 1:
        p.error("Dimensions, fps, samples and workers must be positive")
    errors, warnings = lint_file(args.scene)
    if errors:
        p.error("\n".join(errors))
    source = args.scene.read_text()
    files, objects, notices = inspect_assets(source)
    count, shots = timeline(source, args.fps)
    if args.audio:
        duration = float(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "csv=p=0",
                    args.audio,
                ],
                text=True,
            )
        )
        if abs(duration - count / args.fps) > 1 / args.fps:
            action = "trimmed" if duration > count / args.fps else "padded with silence"
            notices.append(
                f"Audio {duration:.2f}s will be {action} to match the {count / args.fps:.2f}s scene"
            )
    extra = [int(n) for n in re.findall(r"//\s*@proof\s+(\d+)", source)]
    heroes = sorted(
        set(args.hero_frame)
        | {int(n) for n in re.findall(r"(?m)^\s*//\s*@hero\s+(\d+)", source)}
    )
    extra.extend(heroes)
    if any(n < 0 or n >= count for n in extra) or args.still >= count:
        p.error("Requested proof or still is outside the movie")
    config = (args.width, args.height, args.fps, args.spp, count)
    key = fingerprint(files | {args.binary, args.scene}, config)
    report = {
        "native_size": [args.width, args.height],
        "spp": args.spp,
        "fps": args.fps,
        "frames": count,
        "assets": objects,
        "shots": [],
        "warnings": warnings + notices,
        "signature": key,
    }
    if args.still >= 0:
        frame = raw(
            args.binary, args.still, args.width, args.height, args.fps, args.spp, use_gpu=args.gpu
        )
        Image.frombytes("RGB", (args.width, args.height), frame).save(args.output)
    else:
        review(args, shots, extra, report)
        if args.proof_only:
            report["heroes"] = [hero_proof(args, n) for n in heroes]
            for proof in report["heroes"]:
                report["warnings"].extend(
                    f"Hero f{proof['frame']}: {issue}" for issue in proof["issues"]
                )
    report_path = args.board.with_suffix(".review.json" if args.proof_only else ".json")
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    for warning in report["warnings"]:
        print("[review]", warning, file=sys.stderr)
    if args.still < 0:
        print(
            "[review] Inspect framing, material detail and movement:",
            args.board,
            file=sys.stderr,
        )
        if not args.proof_only:
            cache = args.board.parent / ".first-light" / key
            print("[cache]", cache, file=sys.stderr)
            encode(args, count, cache)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit(f"[first-light] {exc}")
