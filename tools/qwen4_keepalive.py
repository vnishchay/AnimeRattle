#!/usr/bin/env python3
"""Rock-solid Qwen4 keepalive daemon for cmux workspace.

Pings /v1/models and sends a minimal 4-token /v1/chat/completions heartbeat
every INTERVAL seconds (default 240s, well inside the 5-minute window) so
Colab + Cloudflare tunnel + vLLM never idle-disconnect.
"""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE_URL = os.environ.get("QWEN4_BASE_URL", "https://preston-techrepublic-tent-revolution.trycloudflare.com/v1").rstrip("/")
API_KEY = os.environ.get("QWEN4_API_KEY", "")
MODEL = os.environ.get("QWEN4_MODEL", "qwen4")
INTERVAL = int(os.environ.get("QWEN4_KEEPALIVE_INTERVAL", "240"))
LOG_FILE = Path("/home/alfred/AnimeRattle/factory/keepalive.log")


def ping_once():
    ts = datetime.now(timezone.utc).isoformat()
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    models_status = "ERR"
    chat_status = "ERR"
    try:
        req = urllib.request.Request(f"{BASE_URL}/models", headers=headers)
        with urllib.request.urlopen(req, timeout=30) as resp:
            models_status = str(resp.status)
    except Exception as e:
        models_status = f"ERR:{type(e).__name__}:{e}"

    try:
        payload = json.dumps({
            "model": MODEL,
            "messages": [{"role": "user", "content": "ping"}],
            "max_tokens": 4,
            "temperature": 0.0,
            "chat_template_kwargs": {"enable_thinking": False},
        }).encode()
        req = urllib.request.Request(f"{BASE_URL}/chat/completions", data=payload, headers=headers)
        with urllib.request.urlopen(req, timeout=45) as resp:
            chat_status = str(resp.status)
    except Exception as e:
        chat_status = f"ERR:{type(e).__name__}:{e}"

    line = f"{ts} keepalive url={BASE_URL} models={models_status} chat={chat_status}"
    print(line, flush=True)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a") as f:
        f.write(line + "\n")


def main():
    if not API_KEY:
        print("ERROR: QWEN4_API_KEY not set", file=sys.stderr, flush=True)
        sys.exit(1)
    print(f"[qwen4_keepalive] Starting keepalive every {INTERVAL}s against {BASE_URL} (model={MODEL})", flush=True)
    while True:
        ping_once()
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
