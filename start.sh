#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if ! command -v ffmpeg >/dev/null; then
  sudo apt-get update
  sudo apt-get install -y ffmpeg
fi
if [[ ! -x .venv/bin/python ]]; then python3 -m venv .venv; fi
export PATH="$PWD/.venv/bin:$PWD/.venv/node_modules/.bin:$PATH"
if ! command -v deno >/dev/null; then
  npm install --prefix .venv --no-audit --no-fund deno@2
fi
deno --version
python -m pip install -q -U -r requirements.txt
python test_bot.py
if [[ "${1:-}" == "--check" ]]; then exit 0; fi
exec python -u bot.py
