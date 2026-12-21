#!/usr/bin/env python3
"""Unified test runner and dashboard status updater for AnimeRattle."""
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path('/home/alfred/AnimeRattle')
RENDERS_DIR = ROOT / 'renders'
MIN_RENDER_BYTES = 10 * 1024

sys.path.insert(0, str(ROOT / 'dashboard'))
import update_status  # noqa: E402

SUITES = [
    {
        'name': 'test_native_core.c',
        'layer': 'Native C11 Core & BVH',
        'cmd': ['./tests/test_native_core'],
        'kind': 'c',
        'notes': 'C11 core, 8 geometries, SAH BVH, animation',
    },
    {
        'name': 'test_render_utils.c',
        'layer': 'Native C11 Render Utils',
        'cmd': ['./tests/test_render_utils'],
        'kind': 'c',
        'notes': 'C11 textures, 5-pass A-Trous denoiser, ACES, JSON',
    },
    {
        'name': 'test_pathtracer.c',
        'layer': 'Cycles-Grade PBR Path Tracer',
        'cmd': ['./tests/test_pathtracer'],
        'kind': 'c',
        'notes': 'C11 Cycles-grade PBR path tracer',
    },
    {
        'name': 'test_sdk.py',
        'layer': 'Three.js Python SDK & CLI',
        'cmd': [sys.executable, '-m', 'unittest', 'tests/test_sdk.py'],
        'kind': 'unittest',
        'notes': 'Three.js Python SDK & CLI unittest suite',
    },
    {
        'name': 'test_rattle_syntax.py',
        'layer': 'Scene IR & Rattle Verifier',
        'cmd': [sys.executable, '-m', 'unittest', 'tests/test_rattle_syntax.py'],
        'kind': 'unittest',
        'notes': 'Scene IR v1 JSON & Rattle crate syntax verifier',
    },
    {
        'name': 'test_agent_tools.py',
        'layer': 'Agent Autofix, Scene Compiler, QA & Importer',
        'cmd': [sys.executable, '-m', 'unittest', 'tests/test_agent_tools.py', 'tests/test_first_light.py',
                'tests/test_production_assets.py', 'tests/test_shot_diagnostics.py'],
        'kind': 'unittest',
        'notes': 'Rattle autofixer, JSON->.rt compiler, storyboard, frame QA & STL/GLB importer',
    },
]

KNOWN_RENDERS = {
    'pbr_materials.png': {
        'title': 'PBR Materials & Glass Showcase',
        'meta': '640x400 · 48 SPP · A-Trous',
        'description': 'Mirror chrome, brushed gold, emerald Beer-Lambert glass, terracotta ceramic, glowing amber core + dual softboxes',
    },
    'studio_cornell.png': {
        'title': 'Studio Softbox Cornell Box',
        'meta': '512x512 · 48 SPP · A-Trous',
        'description': 'Red/green GI color bleed, overhead quad softbox penumbra, mirror sphere, glass torus, brushed-gold box',
    },
    'hierarchical_rig.mp4': {
        'title': 'Hierarchical 3D Kinetic Rig',
        'meta': '540x540 · 60f @ 30fps',
        'description': 'Parent-child Object3D articulated kinetic sculpture + AnimationMixer orbiting camera track',
    },
    'foodtech_hero.mp4': {
        'title': 'Food-Tech 9:16 Hero Product Shot',
        'meta': '540x960 · 60f @ 30fps · DOF',
        'description': 'Translucent glass bowl on marble counter with orbiting glowing probiotic crystals & rack-focus DOF',
    },
    'railroad_short.mp4': {
        'title': 'Railroad Short Recreation',
        'meta': 'MP4 render',
        'description': 'Rattle + Native 3D recreation of reference railroad sequence',
    },
    'railroad_vs_ref.jpg': {
        'title': 'Railroad Render vs Reference',
        'meta': 'Side-by-side comparison',
        'description': 'Comparison sheet of AnimeRattle railroad render against reference Short',
    },
}

RENDER_ORDER = list(KNOWN_RENDERS.keys())


def parse_counts(kind, output, returncode):
    """Extract (passed, total) from C11 binary or Python unittest output."""
    if kind == 'c':
        m = re.search(r'(\d+)\s+(?:tests\s+run|checks),\s*(\d+)\s+(?:assertion\s+)?failures?', output)
        if m:
            total = int(m.group(1))
            failed = int(m.group(2))
            return max(0, total - failed), total
    else:
        m = re.search(r'Ran\s+(\d+)\s+tests?\s+in\s+[\d.]+s', output)
        if m:
            total = int(m.group(1))
            failed = 0
            fm = re.search(r'FAILED\s*\(([^)]+)\)', output)
            if fm:
                for count_m in re.finditer(r'(?:failures|errors)=(\d+)', fm.group(1)):
                    failed += int(count_m.group(1))
            return max(0, total - failed), total
    return (1, 1) if returncode == 0 else (0, 1)


def run_suite(suite):
    start = time.perf_counter()
    proc = subprocess.run(
        suite['cmd'],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    elapsed = time.perf_counter() - start
    passed, total = parse_counts(suite['kind'], proc.stdout, proc.returncode)
    ok = proc.returncode == 0 and passed == total
    result = {
        'name': suite['name'],
        'layer': suite['layer'],
        'status': 'pass' if ok else 'fail',
        'passed': passed,
        'total': total,
        'duration': f'{elapsed:.2f}s',
        'notes': suite['notes'],
    }
    return ok, result, proc.stdout


def scan_renders(existing_renders):
    """Scan renders/ for valid .png/.jpg/.mp4 outputs (>10KB, excluding smoke/sheet)."""
    existing_by_file = {r['file']: r for r in existing_renders if isinstance(r, dict) and 'file' in r}
    found = []
    if not RENDERS_DIR.is_dir():
        return found

    for path in sorted(RENDERS_DIR.iterdir()):
        if not path.is_file():
            continue
        if path.suffix.lower() not in ('.png', '.jpg', '.mp4'):
            continue
        name = path.name
        lower = name.lower()
        if '_smoke' in lower or '_sheet' in lower:
            continue
        if path.stat().st_size <= MIN_RENDER_BYTES:
            continue

        prev = existing_by_file.get(name, {})
        meta_defaults = KNOWN_RENDERS.get(name, {})
        size_kb = path.stat().st_size / 1024
        found.append({
            'title': prev.get('title') or meta_defaults.get('title') or path.stem.replace('_', ' ').title(),
            'file': name,
            'type': 'video' if path.suffix.lower() == '.mp4' else 'image',
            'meta': prev.get('meta') or meta_defaults.get('meta') or f'{size_kb:.0f} KB',
            'description': prev.get('description') or meta_defaults.get('description') or f'Rendered output ({size_kb:.0f} KB)',
        })

    found.sort(key=lambda r: (RENDER_ORDER.index(r['file']) if r['file'] in RENDER_ORDER else len(RENDER_ORDER), r['file']))
    return found


def main():
    t0 = time.perf_counter()
    results = []
    all_pass = True

    print('=== AnimeRattle Unified Test Runner ===')
    for suite in SUITES:
        ok, entry, output = run_suite(suite)
        results.append(entry)
        tag = 'PASS' if ok else 'FAIL'
        print(f"[{tag}] {entry['name']:<22} {entry['passed']:>3}/{entry['total']:<3} ({entry['duration']})")
        if not ok:
            all_pass = False
            tail = '\n'.join(output.strip().splitlines()[-10:])
            if tail:
                print(tail)

    total_elapsed = time.perf_counter() - t0
    total_passed = sum(r['passed'] for r in results)
    total_tests = sum(r['total'] for r in results)

    data = update_status.load_status()
    renders = scan_renders(data.get('renders', []))
    data['tests'] = results
    data['renders'] = renders
    data['overall_status'] = 'PASS' if all_pass else 'FAIL'

    ts = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
    log_line = (
        f"[test-runner {ts}] {data['overall_status']}: "
        f"{total_passed}/{total_tests} checks across {len(results)} suites in {total_elapsed:.2f}s; "
        f"{len(renders)} renders indexed."
    )
    data.setdefault('logs', []).append(log_line)
    update_status.save_status(data)

    print(f'\nSummary: {data["overall_status"]} — {total_passed}/{total_tests} passed in {total_elapsed:.2f}s | {len(renders)} renders')
    print(f'Updated: {update_status.STATUS}')
    return 0 if all_pass else 1


if __name__ == '__main__':
    raise SystemExit(main())
