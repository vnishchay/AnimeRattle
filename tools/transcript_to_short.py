#!/usr/bin/env python3
"""AnimeRattle v4.0 Transcript-to-Audio + Procedural Foley SFX + Word-Sync Pipeline.

Given a script JSON:
  1. Synthesizes broadcast-grade neural narration via `uvx edge-tts` (e.g. en-US-GuyNeural)
     along with exact `.vtt` subtitle timings.
  2. Synthesizes clean procedural foley SFX (train rumble, rail clack-clack, steam whistle,
     whoosh cut, pop accent, metal bend) + subtle ducked cinematic score bed in pure Python.
  3. Mixes Voiceover + Foley SFX + Ducked Score Bed via FFmpeg with broadcast loudness
     normalization (`-14 LUFS`) into `<out_dir>/mix.m4a`.
  4. Emits `<out_dir>/cues.json` containing frame-accurate 1-2 word `ricks_caption` cues
     synced directly to the real spoken narration!
"""
import argparse
import json
import math
import random
import re
import struct
import subprocess
import wave
from pathlib import Path

SR = 44100


def write_wav(path: Path, samples):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        buf = bytearray(len(samples) * 2)
        for i, v in enumerate(samples):
            iv = int(max(-1.0, min(1.0, v)) * 32767.0)
            struct.pack_into("<h", buf, i * 2, iv)
        wf.writeframes(buf)


def add_sfx(buf, t_start: float, kind: str, gain: float = 0.65):
    n_tot = len(buf)
    i0 = int(t_start * SR)
    rng = random.Random(int(t_start * 1000) + hash(kind))

    if kind == "whoosh":
        dur = 0.32
        n = int(dur * SR)
        lp = 0.0
        for i in range(n):
            idx = i0 + i
            if 0 <= idx < n_tot:
                u = i / n
                env = math.sin(u * math.pi) ** 1.6
                alpha = 0.04 + 0.28 * math.sin(u * math.pi)
                lp += alpha * (rng.uniform(-1.0, 1.0) - lp)
                buf[idx] += lp * env * gain * 0.85

    elif kind == "pop":
        dur = 0.14
        n = int(dur * SR)
        ph = 0.0
        for i in range(n):
            idx = i0 + i
            if 0 <= idx < n_tot:
                u = i / n
                freq = 260.0 + 520.0 * math.exp(-u * 14.0)
                ph += 2.0 * math.pi * freq / SR
                env = math.exp(-u * 22.0)
                buf[idx] += math.sin(ph) * env * gain * 0.75

    elif kind == "rail_clack":
        # Authentic double metallic CLACK-CLACK!
        for off in (0.0, 0.16):
            j0 = i0 + int(off * SR)
            n = int(0.11 * SR)
            for i in range(n):
                idx = j0 + i
                if 0 <= idx < n_tot:
                    u = i / n
                    t = i / SR
                    env = math.exp(-u * 28.0)
                    sig = (
                        0.45 * math.sin(2.0 * math.pi * 420.0 * t)
                        + 0.35 * math.sin(2.0 * math.pi * 1180.0 * t)
                        + 0.25 * math.sin(2.0 * math.pi * 2450.0 * t)
                        + 0.30 * rng.uniform(-1.0, 1.0)
                    )
                    buf[idx] += sig * env * gain * 0.7

    elif kind == "steam_whistle":
        dur = 1.15
        n = int(dur * SR)
        for i in range(n):
            idx = i0 + i
            if 0 <= idx < n_tot:
                u = i / n
                t = i / SR
                env = min(1.0, u / 0.10) * min(1.0, (1.0 - u) / 0.22)
                vib = 1.0 + 0.008 * math.sin(2.0 * math.pi * 5.5 * t)
                sig = (
                    0.45 * math.sin(2.0 * math.pi * 587.3 * vib * t)
                    + 0.35 * math.sin(2.0 * math.pi * 698.5 * vib * t)
                    + 0.25 * math.sin(2.0 * math.pi * 880.0 * vib * t)
                    + 0.08 * rng.uniform(-1.0, 1.0)
                )
                buf[idx] += sig * env * gain * 0.45

    elif kind == "metal_bend":
        dur = 0.85
        n = int(dur * SR)
        ph = 0.0
        for i in range(n):
            idx = i0 + i
            if 0 <= idx < n_tot:
                u = i / n
                freq = 140.0 - 55.0 * u + 18.0 * math.sin(u * 24.0)
                ph += 2.0 * math.pi * freq / SR
                env = math.sin(u * math.pi) ** 0.8
                sig = math.tanh(2.2 * (math.sin(ph) + 0.5 * math.sin(ph * 2.7)))
                buf[idx] += sig * env * gain * 0.65

    elif kind == "train_chug":
        dur = 4.0
        n = int(dur * SR)
        lp = 0.0
        for i in range(n):
            idx = i0 + i
            if 0 <= idx < n_tot:
                t = i / SR
                u = i / n
                fade = min(1.0, u / 0.12) * min(1.0, (1.0 - u) / 0.15)
                chug = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(2.0 * math.pi * 4.2 * t)) ** 2
                lp += 0.06 * (rng.uniform(-1.0, 1.0) - lp)
                rumble = 0.4 * math.sin(2.0 * math.pi * 58.0 * t) + 0.6 * lp
                buf[idx] += rumble * chug * fade * gain * 0.45


def synth_score_bed(duration: float) -> list:
    """Subtle warm cinematic pulse bed (ducked under narration)."""
    n = int(duration * SR)
    buf = [0.0] * n
    # Warm D-minor/F-major storytelling arpeggio notes (Hz)
    chords = [
        (146.83, 220.00, 293.66, 349.23),  # Dm
        (116.54, 174.61, 233.08, 293.66),  # Bb
        (130.81, 196.00, 261.63, 329.63),  # C
        (146.83, 220.00, 293.66, 329.63),  # Dm9
    ]
    beat_dur = 0.5  # 120 BPM
    for i in range(n):
        t = i / SR
        bar = int(t / (beat_dur * 4.0)) % len(chords)
        step = int(t / (beat_dur * 0.5)) % 4
        local = (t % (beat_dur * 0.5)) / (beat_dur * 0.5)
        f_bass = chords[bar][0] * 0.5
        f_arp = chords[bar][step]
        arp_env = math.exp(-local * 5.2)
        bass_env = 0.65 + 0.35 * math.sin(2.0 * math.pi * 1.0 * t)
        fade = min(1.0, t / 0.8) * min(1.0, max(0.0, (duration - t) / 1.0))
        sig = (
            0.30 * math.sin(2.0 * math.pi * f_bass * t) * bass_env
            + 0.22 * math.sin(2.0 * math.pi * f_arp * t) * arp_env
            + 0.08 * math.sin(2.0 * math.pi * f_arp * 2.0 * t) * arp_env
        )
        buf[i] = sig * fade * 0.14
    return buf


def parse_vtt_to_ricks_words(vtt_path: Path):
    """Parse edge-tts .vtt into tight 1-2 word viral RicksClips caption windows."""
    text = vtt_path.read_text(encoding="utf-8", errors="ignore")
    pat = re.compile(
        r"(\d{2}:\d{2}:\d{2}[.,]\d{3})\s+-->\s+(\d{2}:\d{2}:\d{2}[.,]\d{3})\s*\n([^\n]+)"
    )

    def to_sec(ts: str) -> float:
        h, m, s = ts.replace(",", ".").split(":")
        return int(h) * 3600 + int(m) * 60 + float(s)

    chunks = []
    for m in pat.finditer(text):
        t0, t1, phrase = to_sec(m.group(1)), to_sec(m.group(2)), m.group(3).strip()
        words = phrase.split()
        if not words:
            continue
        # Group into crisp 1-2 word beats just like RicksClips3000!
        groups = []
        i = 0
        while i < len(words):
            if i + 1 < len(words) and len(words[i]) + len(words[i + 1]) <= 11:
                groups.append(words[i] + " " + words[i + 1])
                i += 2
            else:
                groups.append(words[i])
                i += 1
        span = max(0.08, t1 - t0)
        dt = span / len(groups)
        for gi, grp in enumerate(groups):
            chunks.append({
                "text": grp,
                "start": round(t0 + gi * dt, 3),
                "end": round(t0 + (gi + 1) * dt, 3),
            })
    return chunks


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        text=True,
    ).strip()
    return float(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()

    spec = json.loads(args.script.read_text())
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    voice = spec.get("voice", "en-US-GuyNeural")
    rate = spec.get("rate", "+8%")
    narration = spec["narration"].strip()

    vo_mp3 = out_dir / "voiceover.mp3"
    vo_vtt = out_dir / "voiceover.vtt"
    subprocess.run(
        [
            "uvx", "edge-tts",
            "--voice", voice,
            "--rate", rate,
            "--text", narration,
            "--write-media", str(vo_mp3),
            "--write-subtitles", str(vo_vtt),
        ],
        check=True,
    )
    vo_dur = probe_duration(vo_mp3)
    target_dur = max(float(spec.get("duration", vo_dur + 0.8)), vo_dur + 0.4)
    print(f"[tts] voice={voice} vo_dur={vo_dur:.2f}s target_dur={target_dur:.2f}s")

    # Synthesize foley SFX + subtle score bed
    sfx_buf = [0.0] * int(target_dur * SR)
    for cue in spec.get("sfx", []):
        add_sfx(sfx_buf, float(cue["time"]), cue["kind"], float(cue.get("gain", 0.65)))
    sfx_wav = out_dir / "sfx.wav"
    write_wav(sfx_wav, sfx_buf)

    bed_wav = out_dir / "score_bed.wav"
    write_wav(bed_wav, synth_score_bed(target_dur))

    # Mix voiceover + foley SFX + ducked score bed with broadcast loudness normalization
    mix_m4a = out_dir / "mix.m4a"
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-i", str(vo_mp3),
            "-i", str(sfx_wav),
            "-i", str(bed_wav),
            "-filter_complex",
            "[0:a]aresample=44100,volume=1.35[vo];"
            "[1:a]aresample=44100,volume=0.72[sfx];"
            "[2:a]aresample=44100,volume=0.55[bed];"
            "[vo][sfx][bed]amix=inputs=3:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[out]",
            "-map", "[out]",
            "-t", f"{target_dur:.3f}",
            "-c:a", "aac", "-b:a", "192k",
            str(mix_m4a),
        ],
        check=True,
    )

    words = parse_vtt_to_ricks_words(vo_vtt)
    cues = {
        "duration": round(target_dur, 3),
        "overlays": [
            {
                "type": "ricks_caption",
                "start": 0.0,
                "end": round(target_dur, 3),
                "y": 1320,
                "words": words,
            }
        ],
    }
    for extra in spec.get("extra_overlays", []):
        cues["overlays"].append(extra)

    cues_json = out_dir / "cues.json"
    cues_json.write_text(json.dumps(cues, indent=2) + "\n")
    print(f"[done] mix={mix_m4a} cues={cues_json} ({len(words)} caption beats)")


if __name__ == "__main__":
    main()
