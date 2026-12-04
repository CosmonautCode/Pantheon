@echo off
cd /d "%~dp0"
uv run uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8090
