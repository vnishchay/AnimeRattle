# Contributing to AnimeRattle

Thank you for your interest in contributing to **AnimeRattle**! Whether you are adding a new reusable 3D Lego-brick library, improving the pure-Rattle CPU ray-tracer or SPH fluid solver, or expanding the Python scene compiler and importers, PRs are very welcome.

## Good First Contributions
1. **New 3D Asset Crates (`rattle_ai/lib/lego_*.rt`):** Add modular procedural 3D props, vehicles, architecture, or flora, then run `python3 tools/build_asset_registry.py` to register them in `assets_registry.json`.
2. **Articulated 3D Poses & Props (`rattle_ai/lib/char3d_rig.rt`):** Add new `Pose3D` animations or hand-socket props.
3. **Engine & Shading Upgrades (`rattle_ai/studio_engine.rt`):** Improve BVH splitting, add new procedural materials, soft area lights, or HDRI environment maps.
4. **Importers & Tooling (`tools/`):** Expand `tools/import_asset.py` (e.g., `.gltf` external buffers, vertex normals/UVs) or add new camera choreography presets to `tools/scene_compiler.py`.

## Rattle Coding Guidelines
- Start every `.rt` file with `#![dialect(Rust)]`.
- Use explicit `f64` literals (`0.0`, `1.0`) and `while` loops (avoid `for i in 0..n` and iterator closures).
- Validate any `.rt` module with `python3 tools/lint_rattle_module.py <file.rt>`.

## Running Tests Before Opening a PR
```bash
python3 tests/run_all_tests.py
```
All C11 core, pathtracer, Python SDK, Rattle syntax, and agent-tooling tests should pass cleanly.
