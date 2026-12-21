#!/usr/bin/env python3
"""
AnimeRattle 1904 Olympic Marathon Benchmark — Audio-First Alignment,
Custom Foley SFX, Upbeat Ragtime BGM with Hard 0.6s Silence Twist Drop,
and Word-Pop Caption Cues Generator.
"""
import json
import math
import random
import re
import struct
import subprocess
import wave
from pathlib import Path

SR = 44100
OUT_DIR = Path("/home/alfred/AnimeRattle/renders/bench_1904")

PART1_TEXT = (
    "In nineteen oh four, the Olympic marathon winner didn't actually run the race. "
    "The afternoon heat hit ninety degrees on dusty unpaved roads, and there was only "
    "one water stop on the entire twenty-five-mile course. Halfway through, a runner "
    "from New York collapsed from exhaustion—so he flagged down a passing car and rode "
    "eleven miles toward the stadium. When the car broke down, he jogged across the "
    "finish line first, waved to the cheering crowd, and almost took the gold medal..."
)
PART2_TEXT = "until the passengers drove up and exposed him."
TWIST_PAUSE = 0.60  # Exact 0.6s hard BGM silence before twist!


def parse_vtt_time(s: str) -> float:
    parts = s.strip().replace(",", ".").split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    return int(parts[0]) * 60 + float(parts[1])


def parse_vtt(vtt_path: Path, offset: float = 0.0):
    text = vtt_path.read_text(encoding="utf-8", errors="replace")
    cues = []
    blocks = re.split(r"\n\s*\n", text)
    for b in blocks:
        m = re.search(r"(\d+:\d+:\d+[.,]\d+)\s*-->\s*(\d+:\d+:\d+[.,]\d+)\s*\n(.+)", b, re.S)
        if not m:
            continue
        t0 = parse_vtt_time(m.group(1)) + offset
        t1 = parse_vtt_time(m.group(2)) + offset
        line = re.sub(r"<[^>]+>", "", m.group(3)).replace("\n", " ").strip()
        if line:
            cues.append({"start": round(t0, 4), "end": round(t1, 4), "text": line})
    return cues


def synth_edge_tts(text: str, out_mp3: Path, out_vtt: Path, voice="en-US-GuyNeural", rate="-4%"):
    cmd = [
        "uvx", "edge-tts",
        "--voice", voice,
        f"--rate={rate}",
        "--text", text,
        "--write-media", str(out_mp3),
        "--write-subtitles", str(out_vtt),
    ]
    subprocess.run(cmd, check=True)


def mp3_to_mono_wav(mp3: Path, wav: Path) -> float:
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(mp3), "-ac", "1", "-ar", str(SR), "-f", "wav", str(wav)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    with wave.open(str(wav), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def read_wav(wav: Path):
    with wave.open(str(wav), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    n = len(raw) // 2
    return [v / 32768.0 for v in struct.unpack(f"<{n}h", raw)]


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


def expand_words(vtt_cues):
    """Interpolate word-level timestamps within each VTT phrase cue."""
    words = []
    for c in vtt_cues:
        toks = [w for w in re.sub(r"[—–\-]+", " ", c["text"]).split() if w.strip()]
        if not toks:
            continue
        dur = max(0.05, c["end"] - c["start"])
        weights = [max(2, len(re.sub(r"[^A-Za-z0-9]", "", w))) for w in toks]
        tot_w = float(sum(weights))
        cur = c["start"]
        for w, wt in zip(toks, weights):
            wdur = dur * (wt / tot_w)
            words.append({
                "word": w,
                "clean": re.sub(r"[^a-z0-9]", "", w.lower()),
                "start": round(cur, 4),
                "end": round(cur + wdur, 4),
            })
            cur += wdur
    return words


def find_phrase_start(words, phrase_tokens, min_t=0.0):
    pt = [re.sub(r"[^a-z0-9]", "", p.lower()) for p in phrase_tokens]
    for i in range(len(words) - len(pt) + 1):
        if words[i]["start"] < min_t:
            continue
        if all(words[i + j]["clean"] == pt[j] for j in range(len(pt))):
            return words[i]["start"]
    # Fallback: match first token
    for w in words:
        if w["start"] >= min_t and w["clean"] == pt[0]:
            return w["start"]
    return min_t


def add_sfx(buf, t0: float, kind: str, gain: float = 0.7):
    n_tot = len(buf)
    i0 = int(t0 * SR)
    rng = random.Random(int(t0 * 1000) + hash(kind))

    if kind == "cicada_heat":
        dur = 3.0
        n = int(dur * SR)
        for i in range(n):
            idx = i0 + i
            if 0 <= idx < n_tot:
                t = i / SR
                env = math.sin(math.pi * (i / n)) ** 0.7
                shimmer = 0.5 + 0.5 * math.sin(2.0 * math.pi * 16.0 * t)
                sig = (
                    0.35 * math.sin(2.0 * math.pi * 4200.0 * t) * shimmer
                    + 0.25 * math.sin(2.0 * math.pi * 4480.0 * t) * shimmer
                    + 0.20 * rng.uniform(-1.0, 1.0) * 0.25
                )
                buf[idx] += sig * env * gain * 0.22

    elif kind == "vintage_horn_skid":
        # Two-tone brass bulb horn "AHOOGA!" + gravel skid
        dur = 0.72
        n = int(dur * SR)
        lp = 0.0
        for i in range(n):
            idx = i0 + i
            if 0 <= idx < n_tot:
                t = i / SR
                u = i / n
                # Horn in first 0.45s
                horn = 0.0
                if t < 0.46:
                    f = 340.0 + 180.0 * math.sin(math.pi * t / 0.46)
                    henv = math.sin(math.pi * t / 0.46) ** 0.5
                    horn = (math.sin(2 * math.pi * f * t) + 0.5 * math.sin(4 * math.pi * f * t) + 0.3 * math.sin(6 * math.pi * f * t)) * henv * 0.45
                # Gravel tire skid
                lp += 0.14 * (rng.uniform(-1.0, 1.0) - lp)
                senv = math.exp(-u * 3.5) * 0.45
                buf[idx] += (horn + lp * senv) * gain

    elif kind == "radiator_clunk":
        # Metallic engine clunk + steam hiss
        dur = 1.15
        n = int(dur * SR)
        for i in range(n):
            idx = i0 + i
            if 0 <= idx < n_tot:
                t = i / SR
                clunk = 0.0
                if t < 0.18:
                    cenv = math.exp(-t * 26.0)
                    clunk = (math.sin(2 * math.pi * 145 * t) + 0.6 * math.sin(2 * math.pi * 310 * t) + 0.4 * rng.uniform(-1, 1)) * cenv * 0.85
                hiss = rng.uniform(-1.0, 1.0) * math.exp(-max(0.0, t - 0.08) * 2.2) * (1.0 if t > 0.08 else 0.0) * 0.28
                buf[idx] += (clunk + hiss) * gain

    elif kind == "medal_ding":
        dur = 0.85
        n = int(dur * SR)
        for i in range(n):
            idx = i0 + i
            if 0 <= idx < n_tot:
                t = i / SR
                env = math.exp(-t * 5.2)
                sig = (
                    0.50 * math.sin(2 * math.pi * 1760.0 * t)
                    + 0.35 * math.sin(2 * math.pi * 2637.0 * t)
                    + 0.25 * math.sin(2 * math.pi * 3520.0 * t)
                )
                buf[idx] += sig * env * gain * 0.55

    elif kind == "record_scratch_sting":
        # Vinyl scratch + dramatic brass chord sting!
        dur = 0.95
        n = int(dur * SR)
        ph = 0.0
        for i in range(n):
            idx = i0 + i
            if 0 <= idx < n_tot:
                t = i / SR
                scratch = 0.0
                if t < 0.22:
                    f = 920.0 - 680.0 * (t / 0.22) + 220.0 * math.sin(2 * math.pi * 28.0 * t)
                    ph += 2 * math.pi * f / SR
                    scratch = (math.sin(ph) + 0.35 * rng.uniform(-1, 1)) * math.sin(math.pi * t / 0.22) * 0.72
                sting = 0.0
                if t >= 0.16:
                    ts = t - 0.16
                    senv = math.exp(-ts * 3.0)
                    # Diminished brass chord (C3, Eb3, Gb3, A3)
                    for freq in (130.8, 155.6, 185.0, 220.0, 261.6):
                        sting += math.sin(2 * math.pi * freq * ts) * 0.18
                    sting *= senv
                buf[idx] += (scratch + sting) * gain


def synth_ragtime_bgm(n_samples: int, cut_start: float, cut_end: float):
    """Upbeat, quirky ragtime/investigative marimba + walking bass bed, HARD SILENCE during [cut_start, cut_end]."""
    buf = [0.0] * n_samples
    bpm = 128.0
    beat_s = 60.0 / bpm
    bass_notes = [130.8, 164.8, 196.0, 164.8, 146.8, 174.6, 196.0, 146.8]
    mel_notes = [523.2, 659.3, 587.3, 523.2, 440.0, 523.2, 587.3, 659.3,
                 784.0, 659.3, 587.3, 523.2, 493.9, 587.3, 523.2, 392.0]
    i0_cut = int(cut_start * SR)
    i1_cut = int(cut_end * SR)

    for i in range(n_samples):
        if i0_cut <= i < i1_cut:
            # EXACT HARD SILENCE (-inf dB) for the 0.6s twist drop!
            buf[i] = 0.0
            continue
        t = i / SR
        b_idx = int(t / beat_s)
        b_frac = (t / beat_s) - b_idx
        sub_idx = int(t / (beat_s * 0.5))
        sub_frac = (t / (beat_s * 0.5)) - sub_idx

        # Plucky walking upright bass
        fb = bass_notes[b_idx % len(bass_notes)]
        bass = math.sin(2 * math.pi * fb * t) * math.exp(-b_frac * 5.0) * 0.36
        # Quirky ragtime pizzicato/marimba melody
        fm = mel_notes[sub_idx % len(mel_notes)]
        mel = (math.sin(2 * math.pi * fm * t) + 0.25 * math.sin(4 * math.pi * fm * t)) * math.exp(-sub_frac * 8.5) * 0.22
        # Soft brush snare tick on offbeats
        tick = 0.0
        if b_idx % 2 == 1 and b_frac < 0.06:
            tick = math.sin(2 * math.pi * 1200.0 * t) * math.exp(-b_frac * 55.0) * 0.08
        # Slight fade-in/out at edges, abrupt cut at twist drop
        fade = 1.0
        if t < 0.25:
            fade = t / 0.25
        elif t > (n_samples / SR) - 0.35:
            fade = max(0.0, ((n_samples / SR) - t) / 0.35)
        buf[i] = (bass + mel + tick) * fade * 0.26  # ~ -11 dB below VO
    return buf


def build_caption_cues(words):
    """Build 2-4 word pop captions in lower-center safe zone, highlighting emphasis phrases."""
    emphasis = {"nineteen", "oh", "four", "one", "water", "stop", "exposed", "him", "gold", "medal", "eleven", "miles"}
    cues = []
    i = 0
    while i < len(words):
        chunk = words[i : i + 3]
        text = " ".join(w["word"] for w in chunk).upper()
        is_emp = any(w["clean"] in emphasis for w in chunk)
        t0 = chunk[0]["start"]
        t1 = chunk[-1]["end"]
        cues.append({
            "type": "ricks_caption",
            "start": round(t0, 3),
            "end": round(t1, 3),
            "text": text,
            "highlight": is_emp,
            "y_frac": 0.78,  # Safe zone: 15-22% from bottom, clear of faces & Shorts UI
        })
        i += 3
    return cues


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p1_mp3, p1_vtt, p1_wav = OUT_DIR / "vo_p1.mp3", OUT_DIR / "vo_p1.vtt", OUT_DIR / "vo_p1.wav"
    p2_mp3, p2_vtt, p2_wav = OUT_DIR / "vo_p2.mp3", OUT_DIR / "vo_p2.vtt", OUT_DIR / "vo_p2.wav"

    print("[1/4] Synthesizing VO via edge-tts...")
    synth_edge_tts(PART1_TEXT, p1_mp3, p1_vtt)
    synth_edge_tts(PART2_TEXT, p2_mp3, p2_vtt)

    d1 = mp3_to_mono_wav(p1_mp3, p1_wav)
    d2 = mp3_to_mono_wav(p2_mp3, p2_wav)
    s1 = read_wav(p1_wav)
    s2 = read_wav(p2_wav)

    # Trim tiny trailing silence on part 1 so the 0.60s twist pause is crisp!
    while len(s1) > SR and abs(s1[-1]) < 0.008:
        s1.pop()
    d1_trim = len(s1) / float(SR)

    pause_n = int(TWIST_PAUSE * SR)
    tail_pad = int(0.65 * SR)
    vo_full = s1 + ([0.0] * pause_n) + s2 + ([0.0] * tail_pad)
    # Peak normalize VO to -1.0 dB (~0.891)
    pk = max(1e-6, max(abs(x) for x in vo_full))
    vo_norm = [x * (0.891 / pk) for x in vo_full]
    total_dur = len(vo_norm) / float(SR)

    p1_cues = parse_vtt(p1_vtt, offset=0.0)
    p2_offset = d1_trim + TWIST_PAUSE
    p2_cues = parse_vtt(p2_vtt, offset=p2_offset)
    words = expand_words(p1_cues) + expand_words(p2_cues)

    # Word-locked 10-shot cut timestamps (strictly monotonic, anchored to spoken trigger words!)
    t1 = 0.0
    t2 = find_phrase_start(words, ["the", "afternoon", "heat"], t1 + 1.0)
    t3 = find_phrase_start(words, ["only", "one", "water"], t2 + 1.0)
    t4 = find_phrase_start(words, ["halfway", "through"], t3 + 1.0)
    t5 = find_phrase_start(words, ["so", "he", "flagged"], t4 + 1.0)
    t6 = find_phrase_start(words, ["and", "rode", "eleven"], t5 + 1.0)
    t7 = find_phrase_start(words, ["when", "the", "car"], t6 + 1.0)
    t8 = find_phrase_start(words, ["he", "jogged", "across"], t7 + 1.0)
    t9 = find_phrase_start(words, ["almost", "took"], t8 + 1.0)
    t10 = round(p2_offset, 4)
    shots = [
        {"shot": 1, "trigger": "In nineteen oh four", "t_word": t1},
        {"shot": 2, "trigger": "The afternoon heat", "t_word": t2},
        {"shot": 3, "trigger": "only one water stop", "t_word": t3},
        {"shot": 4, "trigger": "Halfway through", "t_word": t4},
        {"shot": 5, "trigger": "so he flagged", "t_word": t5},
        {"shot": 6, "trigger": "and rode eleven", "t_word": t6},
        {"shot": 7, "trigger": "When the car", "t_word": t7},
        {"shot": 8, "trigger": "he jogged across", "t_word": t8},
        {"shot": 9, "trigger": "almost took", "t_word": t9},
        {"shot": 10, "trigger": "until the passengers", "t_word": t10},
    ]
    for idx, sh in enumerate(shots):
        sh["t_cut"] = sh["t_word"]
        sh["t_end"] = round(shots[idx + 1]["t_word"] if idx + 1 < len(shots) else total_dur, 4)

    print("[2/4] Mixing Ragtime BGM (with exact 0.60s hard silence drop) + 5 Foley SFX...")
    bgm = synth_ragtime_bgm(len(vo_norm), d1_trim, p2_offset)
    sfx = [0.0] * len(vo_norm)
    add_sfx(sfx, shots[1]["t_cut"], "cicada_heat", 0.70)
    add_sfx(sfx, shots[4]["t_cut"] + 0.45, "vintage_horn_skid", 0.78)
    add_sfx(sfx, find_phrase_start(words, ["broke", "down"], shots[6]["t_cut"]), "radiator_clunk", 0.80)
    add_sfx(sfx, find_phrase_start(words, ["gold", "medal"], shots[8]["t_cut"]), "medal_ding", 0.75)
    add_sfx(sfx, p2_offset - 0.04, "record_scratch_sting", 0.85)

    # Combine VO + BGM + SFX with soft limiter
    mix = [0.0] * len(vo_norm)
    for i in range(len(vo_norm)):
        v = vo_norm[i] + bgm[i] + sfx[i]
        if abs(v) > 0.94:
            v = math.copysign(0.94 + 0.05 * math.tanh((abs(v) - 0.94) * 5.0), v)
        mix[i] = v

    mix_wav = OUT_DIR / "mix.wav"
    bgm_wav = OUT_DIR / "bgm_only.wav"
    mix_m4a = OUT_DIR / "mix.m4a"
    write_wav(mix_wav, mix)
    write_wav(bgm_wav, bgm)
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(mix_wav), "-c:a", "aac", "-b:a", "192k", str(mix_m4a)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    print("[3/4] Writing shot_timings.json, words.json & cues.json...")
    cues = build_caption_cues(words)
    (OUT_DIR / "words.json").write_text(json.dumps(words, indent=2), encoding="utf-8")
    (OUT_DIR / "cues.json").write_text(json.dumps({"cues": cues}, indent=2), encoding="utf-8")
    meta = {
        "total_duration": round(total_dur, 4),
        "fps": 30,
        "total_frames": int(round(total_dur * 30.0)),
        "twist_silence_start": round(d1_trim, 4),
        "twist_silence_end": round(p2_offset, 4),
        "twist_silence_duration": round(TWIST_PAUSE, 4),
        "word_count": len(words),
        "words_per_sec": round(len(words) / max(1.0, total_dur - TWIST_PAUSE), 2),
        "shots": shots,
    }
    (OUT_DIR / "shot_timings.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[4/4] DONE! total={total_dur:.2f}s ({meta['total_frames']} frames @ 30fps) | {len(words)} words ({meta['words_per_sec']} wps) | twist drop: {d1_trim:.2f}s -> {p2_offset:.2f}s")
    for sh in shots:
        print(f"  Shot {sh['shot']:02d}: {sh['t_cut']:6.2f}s -> {sh['t_end']:6.2f}s  ({sh['trigger']})")


if __name__ == "__main__":
    main()
