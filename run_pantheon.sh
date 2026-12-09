#!/usr/bin/env sh
# Start Pantheon: installs what it needs with uv, then opens on http://127.0.0.1:8090
cd "$(dirname "$0")" || exit 1
command -v uv >/dev/null 2>&1 || { echo "Please install uv first: https://docs.astral.sh/uv/"; exit 1; }
uv sync --quiet && uv run python -m app.main
