#!/usr/bin/env python3
"""Parallel Qwen4 Colab Swarm -> Real Anthropic Rattle (.rt) 3D Scene Builder & Compiler."""
import concurrent.futures
import json
import os
import re
import subprocess
import time
import urllib.request
from pathlib import Path

BASE_URL = os.environ.get('QWEN4_BASE_URL', 'https://must-lightning-usb-italia.trycloudflare.com/v1')
API_KEY = os.environ.get('QWEN4_API_KEY', '')
MODEL = os.environ.get('QWEN4_MODEL', 'qwen4')

ROOT = Path('/home/alfred/AnimeRattle')
TEMPLATE = ROOT / 'rattle' / 'real_demo' / 'src' / 'main.rt'
RATTLE_BIN = ROOT / 'bin' / 'rattle'
STDLIB = Path('/home/alfred/AnimeRattle/stdlib')
OUT_DIR = ROOT / 'rattle' / 'real_demo' / 'qwen4_acts'
OUT_DIR.mkdir(parents=True, exist_ok=True)

ENGINE_API_SUMMARY = """
Available functions & types already defined above your code (DO NOT redefine them, DO NOT write `fn main` or `fn render_frame`):
- `Vec3::new(x, y, z)` (`f64`)
- `Color::rgb(r, g, b)` (`f64` in 0.0..1.0; values >1.0 ok for emissive)
- `xf_at(pos: Vec3, rx: f64, ry: f64, rz: f64) -> Xform` (Euler radians)
- `xf_child(parent: Xform, lpos: Vec3, rx: f64, ry: f64, rz: f64) -> Xform`
- `pbr(albedo: Color, roughness: f64, metalness: f64, pattern: u32) -> PBRMaterial`
  (pattern: 0=solid, 1=canyon strata, 2=gravel ballast, 3=wood grain, 4=cap stripes)
- `PBRMaterial::emissive(albedo: Color, glow: Color, roughness: f64, metalness: f64) -> PBRMaterial`
- `Scene::new()` (has `scene.sun = DirectionalLight { dir: Vec3::new(...).norm(), color: Color::rgb(...) }` and `scene.add_point_light(pos, color, intensity)`)
- `add_box(scene: &mut Scene, xf: Xform, w: f64, h: f64, d: f64, mat: PBRMaterial)`
- `add_sphere(scene: &mut Scene, xf: Xform, radius: f64, scale: Vec3, mat: PBRMaterial)`
- `add_ellipsoid(scene: &mut Scene, xf: Xform, rx: f64, ry: f64, rz: f64, mat: PBRMaterial)`
- `Camera::look_at(eye: Vec3, target: Vec3, up: Vec3, fov_deg: f64, aspect: f64) -> Camera` (aspect = 360.0 / 640.0)
- Math helpers: `fmin`, `fmax`, `clamp01`, `t.sin()`, `t.cos()`. Use explicit `f64` literals (e.g., `0.0`, `1.0`, `2.0`).
- IMPORTANT Rattle rules: No `for i in 0..n` with complex closures; use simple `let mut i: usize = 0; while i < n { ... i += 1; }`. Cast `i as f64`. Keep total meshes between 35 and 95 per frame so rendering stays ultra-fast (<15s for 60 frames).
"""

TASKS = [
    (
        'qwen4_act2_bridge',
        'High Canyon Steel Bridge & Top-Hat Mogul Vandergold with 4 glowing golden money bags on a red-carpet platform over a red sandstone canyon gorge; camera swoops across the bridge (t=0..0.5) toward the smiling top-hat mogul and glowing money bags (t=0.5..1.0).',
    ),
    (
        'qwen4_act3_boss',
        'Furious Purple-Faced Bowler-Hat Boss in a gold vest leaning over a foreground steel rail expansion gap on wooden ties in a red sandstone canyon; bright purple head (0.55, 0.14, 0.72), angry V-brows, 4 animated white steam spheres puffing outward from both sides of his head as t goes 0..1; calm striped-cap worker in turquoise vest on the left; dramatic camera push-in.',
    ),
    (
        'qwen4_act5_heat',
        'Extreme macro close-up of two glowing hot steel rails (magenta-to-molten-gold emissive tint) meeting at an expansion gap over gravel ballast and wooden ties under red canyon walls, with a green wooden toolbox and red-and-white thermometer in background; as t goes 0..1, the two rail ends slide closer together until the gap is razor-thin while the camera dollies laterally.',
    ),
    (
        'qwen4_act8_explosion',
        'Climax on a high canyon steel trestle bridge: 12 segmented glowing hot rail boxes along Z violently buckle sideways in X into a sharp S-curve for t=0..0.55; a green-and-brass steam locomotive with glowing golden headlamp and dark smoke puffs charges forward along Z and tilts sharply sideways off the bridge at t=0.55..0.78; at t=0.75..1.0, layered bright emissive orange/yellow/white explosion spheres expand dramatically from radius 0.2 to 4.5 filling the frame!',
    ),
]


def call_qwen4(messages):
    req = urllib.request.Request(
        f'{BASE_URL}/chat/completions',
        data=json.dumps({
            'model': MODEL,
            'messages': messages,
            'temperature': 0.2,
            'max_tokens': 6000,
            'chat_template_kwargs': {'enable_thinking': False},
        }).encode(),
        headers={
            'Authorization': f'Bearer {API_KEY}',
            'Content-Type': 'application/json',
        },
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode())
    msg = data['choices'][0]['message']
    return (msg.get('content') or msg.get('reasoning_content') or '').strip()


def extract_code(text):
    m = re.search(r'```(?:rattle|rust)?\s*(.*?)```', text, re.S)
    return (m.group(1) if m else text).strip()


def compile_rattle(name, src_path, bin_path):
    cmd = [
        str(RATTLE_BIN), 'build', '--unproved', '-O3',
        '--crate-name', name,
        '--output', str(bin_path),
        '--library-crates', 'core,os,access,heap,global,alloc,std',
        f'core={STDLIB}/core/src/lib.rt',
        f'os={STDLIB}/os/src/lib.rt,core',
        f'access={STDLIB}/access/src/lib.rt,core,os',
        f'heap={STDLIB}/heap/src/lib.rt,core,os',
        f'global={STDLIB}/global/src/lib.rt,core,os,heap',
        f'alloc={STDLIB}/alloc/src/lib.rt,core,global',
        f'std={STDLIB}/std/src/lib.rt,core,os,access,heap,global,alloc',
        f'{name}={src_path},core,std',
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    return res.returncode == 0, (res.stderr + '\n' + res.stdout).strip()


def run_worker(name, brief, prefix, suffix):
    t0 = time.time()
    messages = [
        {
            'role': 'system',
            'content': (
                'You are an expert Anthropic Rattle (#![dialect(Rust)]) 3D graphics engineer. '
                'Output ONLY valid Rattle code defining `fn build_scene(t: f64) -> Scene` and `fn build_camera(t: f64) -> Camera` '
                '(plus any private helper functions you want). No prose, no markdown outside one code block, no `fn main`.'
            ),
        },
        {
            'role': 'user',
            'content': f'{ENGINE_API_SUMMARY}\n\nBuild this animated 3D scene (`t` goes from `0.0` to `1.0`):\n{brief}',
        },
    ]

    src_path = OUT_DIR / f'{name}.rt'
    bin_path = ROOT / 'bin' / name
    last_err = ''
    for attempt in range(1, 4):
        reply = call_qwen4(messages)
        code = extract_code(reply)
        src_path.write_text(prefix + '\n// === QWEN4 GENERATED SCENE ===\n' + code + '\n' + suffix)
        ok, out = compile_rattle(name, src_path, bin_path)
        if ok:
            dt = time.time() - t0
            print(f'[OK] {name} compiled with REAL bin/rattle on attempt {attempt} in {dt:.1f}s', flush=True)
            return dict(name=name, ok=True, attempts=attempt, seconds=round(dt, 1), bin=str(bin_path))
        last_err = out[-1200:]
        print(f'[RETRY {attempt}] {name} compile error:\n{last_err[:350]}', flush=True)
        messages.append({'role': 'assistant', 'content': reply})
        messages.append({
            'role': 'user',
            'content': f'Rattle compiler failed with:\n{last_err}\nFix the errors and return ONLY the complete fixed `build_scene` + `build_camera` + helpers code block.',
        })
    return dict(name=name, ok=False, error=last_err[:500])


def main():
    lines = TEMPLATE.read_text().splitlines()
    # Find cut points in main.rt
    cut_a = next(i for i, l in enumerate(lines) if l.startswith('fn canyon_setback'))
    cut_b = next(i for i, l in enumerate(lines) if l.startswith('fn render_frame'))
    prefix = '\n'.join(lines[:cut_a])
    suffix = '\n'.join(lines[cut_b:])

    print(f'Launching 4 parallel Qwen4 ({MODEL}) workers against {BASE_URL}...', flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(run_worker, n, b, prefix, suffix) for n, b in TASKS]
        results = [f.result() for f in futs]

    print('\n=== QWEN4 PARALLEL RATTLE SWARM SUMMARY ===', flush=True)
    print(json.dumps(results, indent=2), flush=True)

    # Render every compiled REAL Rattle binary to MP4 + 4-frame sheet!
    for r in results:
        if not r['ok']:
            continue
        name = r['name']
        mp4 = ROOT / 'renders' / f'{name}.mp4'
        sheet = ROOT / 'renders' / f'{name}_sheet.jpg'
        t0 = time.time()
        p1 = subprocess.Popen([r['bin']], stdout=subprocess.PIPE)
        p2 = subprocess.run([
            'ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
            '-s', '360x640', '-r', '24', '-i', '-', '-c:v', 'libx264', '-crf', '18',
            '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(mp4),
        ], stdin=p1.stdout, check=True)
        p1.wait()
        subprocess.run([
            'ffmpeg', '-v', 'error', '-y', '-i', str(mp4),
            '-vf', "select='eq(n,0)+eq(n,20)+eq(n,40)+eq(n,59)',tile=4x1",
            '-frames:v', '1', str(sheet),
        ], check=True)
        print(f'[RENDERED REAL RATTLE] {mp4.name} in {time.time()-t0:.1f}s', flush=True)


if __name__ == '__main__':
    main()
