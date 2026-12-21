#!/usr/bin/env python3
"""Helper to update /home/alfred/AnimeRattle/dashboard/status.json cleanly."""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path('/home/alfred/AnimeRattle')
STATUS = ROOT / 'dashboard' / 'status.json'


def load_status():
    if STATUS.is_file():
        return json.loads(STATUS.read_text())
    return {
        'overall_status': 'RUNNING',
        'updated_at': '',
        'summary': {},
        'agents': [],
        'tests': [],
        'renders': [],
        'logs': [],
    }


def save_status(data):
    rattle_files = len(list((ROOT / 'rattle').rglob('*.rt')))
    native_files = len(list((ROOT / 'native').rglob('*.[ch]')))
    tests_passed = sum(t.get('passed', 0) for t in data.get('tests', []))
    tests_total = sum(t.get('total', 0) for t in data.get('tests', []))
    data['summary'] = {
        'rattle_files': rattle_files,
        'native_files': native_files,
        'tests_passed': tests_passed,
        'tests_total': tests_total,
        'renders_count': len(data.get('renders', [])),
    }
    data['updated_at'] = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
    STATUS.write_text(json.dumps(data, indent=2))


if __name__ == '__main__':
    d = load_status()
    d['agents'] = [
        {'name': 'GPT-6.3-Astra (Codex)', 'role': '3D Engine & Rattle Architecture', 'status': 'running', 'task': 'Reviewing Three.js crate split, GGX/MIS/BVH math, and Rattle-Native JSON IR'},
        {'name': 'Gemini Carbon (High)', 'role': 'Blender-Grade Rendering & QA', 'status': 'running', 'task': 'Defining Cycles-like PBR, softbox lighting, denoiser, and 4 showcase test scenes'},
    ]
    d['logs'].append('[init] Scaffolded /home/alfred/AnimeRattle and live HTML dashboard.')
    save_status(d)
    print('Updated', STATUS)
