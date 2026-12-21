#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 sculpt.py
python3 highlands.py
python3 temple.py
PYTHONHASHSEED=17 python3 sound.py
