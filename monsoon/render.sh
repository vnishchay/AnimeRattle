#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/scene_lint.py monsoon/first_light.rt
PYTHONHASHSEED=17 python3 monsoon/sound.py
rattle_ai/build_and_render.sh monsoon/first_light.rt monsoon/First-Light.mp4 1080 1920 24 --spp 4 --threads 9 --audio monsoon/lake.wav --no-scale --qa
