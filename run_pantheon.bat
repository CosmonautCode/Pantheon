@echo off
rem Start Pantheon: installs what it needs with uv, then opens on http://127.0.0.1:8090
cd /d "%~dp0"
where uv >nul 2>nul || (echo Please install uv first: https://docs.astral.sh/uv/ & pause & exit /b 1)
uv sync --quiet && uv run python -m app.main
