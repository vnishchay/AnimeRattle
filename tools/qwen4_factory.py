#!/usr/bin/env python3
"""Continuous Parallel Qwen4 Factory -> Real Anthropic Rattle Compiler Gate (105 micro-tasks)."""
import concurrent.futures
import json
import os
import re
import subprocess
import threading
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE_URL = os.environ.get('QWEN4_BASE_URL', 'https://must-lightning-usb-italia.trycloudflare.com/v1')
API_KEY = os.environ.get('QWEN4_API_KEY', '')
MODEL = os.environ.get('QWEN4_MODEL', 'qwen4')
WORKERS = int(os.environ.get('QWEN4_WORKERS', '4'))

ROOT = Path('/home/alfred/AnimeRattle')
RATTLE_BIN = ROOT / 'bin' / 'rattle'
STDLIB = Path('/home/alfred/AnimeRattle/stdlib')
BASE_ENGINE = ROOT / 'rattle_ai' / 'base_engine.rt'
QUEUE_FILE = ROOT / 'factory' / 'task_queue.json'
STATE_FILE = ROOT / 'factory' / 'factory_state.json'
DASHBOARD_STATUS = ROOT / 'dashboard' / 'status.json'
LOCK = threading.Lock()

ENGINE_API_PROMPT = """
You are writing a tiny, AI-native, zero-boilerplate Anthropic Rattle (`#![dialect(Rust)]`) library module.
The base engine is ALREADY defined above your code. DO NOT write `use super::*;`, DO NOT write `fn main()`, DO NOT redefine existing structs.
EXACT existing API available above your code (use ONLY these exact names!):
- `PI: f64`
- `Vec3::new(x, y, z)`, `Vec3::zero()`, `.add(o)`, `.sub(o)`, `.scale(s)`, `.dot(o)`, `.cross(o)`, `.length()`, `.normalize()`
- `Color::new(r, g, b)`, `Color::zero()`, `.add(o)`, `.scale(s)`, `.mul(o)`, `.mix(o, t)` (NOTE: `Color::new`, NOT `Color::rgb`!)
- `xf_at(pos: Vec3, rx: f64, ry: f64, rz: f64) -> Xform`
- `xf_child(parent: Xform, lpos: Vec3, rx: f64, ry: f64, rz: f64) -> Xform`
- `fmin(a, b)`, `fmax(a, b)`, `clamp01(x)`, `fract(x)`, `rand_unit(px: usize, py: usize, k: usize) -> f64`
- `pbr(albedo: Color, roughness: f64, metalness: f64, pattern: u32) -> PBRMaterial`
- `PBRMaterial::new(albedo).with_roughness(r).with_metalness(m).with_emissive(color, strength).with_pattern(p)`
- `Scene::new()`, `scene.add_point_light(PointLight { position: ..., color: ..., intensity: ... })`
- `scene.sun = DirectionalLight { direction: ..., color: ..., intensity: ... }`, `scene.rim = DirectionalLight { ... }`
- `scene.ambient_sky = Color::new(...)`, `scene.ambient_ground = Color::new(...)`
- `add_box(scene: &mut Scene, xf: Xform, w: f64, h: f64, d: f64, mat: PBRMaterial)`
- `add_sphere(scene: &mut Scene, xf: Xform, radius: f64, scale: Vec3, mat: PBRMaterial)`
- `add_ellipsoid(scene: &mut Scene, xf: Xform, rx: f64, ry: f64, rz: f64, mat: PBRMaterial)`
- `Camera::perspective(fov_deg, aspect).with_position(eye).with_target(target)` (NOTE: NO `Camera::look_at`!)
- `BvhData`, `trace(meshes: &Vec<Mesh>, bvh: &BvhData, ox, oy, oz, dx, dy, dz) -> Hit`, `occluded(...)`

Strict Rattle compiler rules:
1. Output ONLY pure Rattle code inside ONE ```rattle ... ``` block (no prose outside).
2. Always use explicit `f64` float literals (`0.0`, `1.0`, `2.0`).
3. Prefer simple `while i < n` loops over complex iterator closures.
4. Keep each module concise (30-110 lines), self-contained, and AI-ergonomic.
"""


def call_qwen4(messages):
    req = urllib.request.Request(
        f'{BASE_URL}/chat/completions',
        data=json.dumps({
            'model': MODEL,
            'messages': messages,
            'temperature': 0.2,
            'max_tokens': 3000,
            'chat_template_kwargs': {'enable_thinking': False},
        }).encode(),
        headers={
            'Authorization': f'Bearer {API_KEY}',
            'Content-Type': 'application/json',
        },
    )
    with urllib.request.urlopen(req, timeout=150) as resp:
        data = json.loads(resp.read().decode())
    msg = data['choices'][0]['message']
    return (msg.get('content') or msg.get('reasoning_content') or '').strip()


def extract_code(text):
    m = re.search(r'```(?:rattle|rust)?\s*\n(.*?)```', text, re.S)
    code = (m.group(1) if m else text).strip()
    # Strip any stray leading/trailing backtick fence lines or `use super::*;`
    lines = [
        l for l in code.splitlines()
        if not l.strip().startswith('```') and l.strip() != 'use super::*;'
    ]
    return '\n'.join(lines).strip()


def compile_check(task_id, combined_src):
    tmp_dir = ROOT / 'factory' / 'tmp_build'
    tmp_dir.mkdir(parents=True, exist_ok=True)
    src = tmp_dir / f'{task_id}.rt'
    out_bin = tmp_dir / f'{task_id}_bin'
    src.write_text(combined_src)
    cmd = [
        str(RATTLE_BIN), 'build', '--unproved',
        '--crate-name', task_id,
        '--output', str(out_bin),
        '--library-crates', 'core,os,access,heap,global,alloc,std',
        f'core={STDLIB}/core/src/lib.rt',
        f'os={STDLIB}/os/src/lib.rt,core',
        f'access={STDLIB}/access/src/lib.rt,core,os',
        f'heap={STDLIB}/heap/src/lib.rt,core,os',
        f'global={STDLIB}/global/src/lib.rt,core,os,heap',
        f'alloc={STDLIB}/alloc/src/lib.rt,core,global',
        f'std={STDLIB}/std/src/lib.rt,core,os,access,heap,global,alloc',
        f'{task_id}={src},core,std',
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if out_bin.exists():
        out_bin.unlink()
    return res.returncode == 0, (res.stderr + '\n' + res.stdout).strip()


def sync_dashboard(tasks):
    done = sum(1 for t in tasks if t['status'] == 'done')
    failed = sum(1 for t in tasks if t['status'] == 'failed')
    running = sum(1 for t in tasks if t['status'] == 'running')
    pending = sum(1 for t in tasks if t['status'] == 'pending')
    state = {
        'updated_at': datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC'),
        'total': len(tasks),
        'done': done,
        'failed': failed,
        'running': running,
        'pending': pending,
        'tasks': tasks,
    }
    STATE_FILE.write_text(json.dumps(state, indent=2))
    QUEUE_FILE.write_text(json.dumps(tasks, indent=2))

    if DASHBOARD_STATUS.is_file():
        d = json.loads(DASHBOARD_STATUS.read_text())
        # Update/insert Qwen4 Factory entry in agents & tests
        d['agents'] = [a for a in d.get('agents', []) if a['name'] != 'Qwen4 Colab Factory (4x Parallel)']
        d['agents'].insert(0, {
            'name': 'Qwen4 Colab Factory (4x Parallel)',
            'role': 'AI-Native Rattle 3D+2D Library (105 Micro-Tasks)',
            'status': 'pass' if pending == 0 and running == 0 and failed == 0 else 'running',
            'task': f'Compiled with REAL bin/rattle: {done}/{len(tasks)} done, {running} active, {pending} queued, {failed} failed',
        })
        d['tests'] = [t for t in d.get('tests', []) if t['name'] != 'rattle_ai_factory (REAL bin/rattle)']
        d['tests'].insert(0, {
            'name': 'rattle_ai_factory (REAL bin/rattle)',
            'layer': 'Real Rattle Compiler Gate',
            'status': 'pass' if failed == 0 and done > 0 else 'running',
            'passed': done,
            'total': len(tasks),
            'duration': 'live',
            'notes': f'105 AI-native Rattle 3D+2D modules compiled live by /home/alfred/AnimeRattle/bin/rattle',
        })
        rattle_files = len(list((ROOT / 'rattle').rglob('*.rt'))) + len(list((ROOT / 'rattle_ai').rglob('*.rt')))
        d.setdefault('summary', {})['rattle_files'] = rattle_files
        d['summary']['tests_passed'] = sum(t.get('passed', 0) for t in d['tests'])
        d['summary']['tests_total'] = sum(t.get('total', 0) for t in d['tests'])
        d['updated_at'] = state['updated_at']
        DASHBOARD_STATUS.write_text(json.dumps(d, indent=2))


def execute_task(task, base_code):
    tid = task['id']
    domain = task['domain']
    out_dir = ROOT / 'rattle_ai' / domain
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f'{tid}.rt'

    messages = [
        {'role': 'system', 'content': ENGINE_API_PROMPT},
        {'role': 'user', 'content': f'Implement module `{tid}` ({domain}):\n{task["spec"]}\n\nRemember: do NOT write `fn main()`. Output ONLY the Rattle module functions/structs.'},
    ]

    last_err = ''
    t0 = time.time()
    for attempt in range(1, 4):
        try:
            reply = call_qwen4(messages)
            code = extract_code(reply)
            combined = base_code + '\n// === MODULE ' + tid + ' ===\n' + code + '\nfn main() {}\n'
            ok, err = compile_check(tid, combined)
            if ok:
                out_path.write_text(f'// AnimeRattle AI-Native Module: {tid} ({domain})\n// Verified compiling with real bin/rattle\n\n{code}\n')
                return True, attempt, round(time.time() - t0, 1), ''
            last_err = err[-900:]
            messages.append({'role': 'assistant', 'content': reply})
            messages.append({
                'role': 'user',
                'content': f'Real `bin/rattle` compiler error:\n{last_err}\nFix the errors and return ONLY the corrected Rattle code block (no `fn main()`).',
            })
        except Exception as e:
            last_err = str(e)
            time.sleep(2)
    return False, 3, round(time.time() - t0, 1), last_err[:300]


def main():
    base_code = BASE_ENGINE.read_text()
    tasks = json.loads(QUEUE_FILE.read_text())
    # Reset any stale 'running' back to 'pending'
    for t in tasks:
        if t['status'] == 'running':
            t['status'] = 'pending'
    sync_dashboard(tasks)

    def worker_loop(wid):
        while True:
            picked = None
            with LOCK:
                for t in tasks:
                    if t['status'] == 'pending':
                        t['status'] = 'running'
                        picked = t
                        break
                if picked:
                    sync_dashboard(tasks)
            if not picked:
                return
            ok, attempts, secs, err = execute_task(picked, base_code)
            with LOCK:
                picked['status'] = 'done' if ok else 'failed'
                picked['attempts'] = attempts
                picked['seconds'] = secs
                if err:
                    picked['error'] = err
                sync_dashboard(tasks)
                tag = 'PASS' if ok else 'FAIL'
                done = sum(1 for x in tasks if x['status'] == 'done')
                print(f'[W{wid} {tag}] {picked["id"]} (att={attempts}, {secs}s) -> {done}/{len(tasks)} compiled', flush=True)

    print(f'Starting Qwen4 Rattle Factory with {WORKERS} parallel workers over {len(tasks)} tasks...', flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = [ex.submit(worker_loop, i + 1) for i in range(WORKERS)]
        for f in futs:
            f.result()
    print('FACTORY_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
