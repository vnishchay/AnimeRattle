#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 tools/scene_lint.py monsoon/first_light.rt
tmp=$(mktemp -d)
for n in 3 74 116; do
 rattle_ai/build_and_render.sh monsoon/first_light.rt "$tmp/$n.png" 342 608 24 --still "$n" --spp 2 --no-scale
done
magick "$tmp/3.png" "$tmp/74.png" "$tmp/116.png" +append "$tmp/look.png"
echo "$tmp/look.png"
