# Pantheon -> ONE self-contained .exe via PyInstaller (plan 21). No folder ships beside it.
# Build:  uv run --group desktop --group dev pyinstaller pantheon_self_contained.spec --noconfirm
# Run:    dist/Pantheon.exe  ->  opens its own window (pywebview), not a browser tab.
#
# The folder build (pantheon.spec) starts faster. This one unpacks itself into a temporary
# folder (%TEMP%\_MEI...) on every start, which takes some seconds; a splash with the logo
# (app/web/splash.png, drawn by scripts/make_icon.py) shows meanwhile, and app/desktop.py
# closes it when the window with its loading bar is up. Windows removes the folder on exit.
#
# The entry point is app/desktop.py: it starts the same servers as app/main.py on a free local port
# and shows them in a window. A built app keeps its data in %LOCALAPPDATA%\Pantheon.
# No .env is bundled: testers enter their own model keys in Settings, so no key ships in the exe.
# Testers need the Microsoft Edge WebView2 runtime (part of Windows 11; a free install on 10).

import os
from pathlib import Path
import sys

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

# collect_submodules("app") imports the app to list its modules: the repo must be on the path.
sys.path.insert(0, os.path.abspath(SPECPATH))

# Some packages read their own installed metadata when imported (genai_prices asks for its
# version). PyInstaller copies that metadata only when asked, so copy it for every runtime
# dependency and everything they need.
RUNTIME = [
    "pydantic-ai-slim", "openai", "genai-prices", "transformers", "torch", "fastapi", "uvicorn",
    "pydantic", "pydantic-settings", "httpx", "numpy", "jinja2", "pywebview",
]  # fmt: skip
METADATA = [item for name in RUNTIME for item in copy_metadata(name, recursive=True)]

# The local engine (plan 28): llama-server and its DLLs, unpacked to llama/ at run time. Run
# scripts/fetch_llama.py first. Without it the build works, and the AI page says the engine is
# missing.
LLAMA = [(str(p), "llama") for p in Path(SPECPATH, "vendor", "llama").glob("*") if p.is_file()]

block_cipher = None

a = Analysis(
    ["app/desktop.py"],
    pathex=["."],
    binaries=LLAMA,  # the local engine (plan 28): scripts/fetch_llama.py fills vendor/llama
    datas=[
        ("THIRD_PARTY_NOTICES.md", "."),  # llama.cpp's licence (plan 28)
        ("LICENSE", "."),  # the licence ships with every copy
        ("app/web", "app/web"),  # the pages, scripts and styles
        ("app/foundation/database_service/migrations", "app/foundation/database_service/migrations"),
        ("app/world/map_service/data", "app/world/map_service/data"),  # the built-in maps
        ("app/sim/scenario_service/data", "app/sim/scenario_service/data"),  # the scenarios
        ("app/agent/local_model_service/data", "app/agent/local_model_service/data"),  # models
        *collect_data_files("webview"),  # pywebview's own scripts
        *METADATA,
    ],
    hiddenimports=[
        "app.main",  # the launcher loads it after the window opens, so name it here
        "pyi_splash",  # desktop.py closes the splash with it, found by name (no import line)
        *collect_submodules("app"),  # services are found by name at run time
        *collect_submodules("webview"),
        "clr",  # pythonnet, for the Windows WebView2 window
        "pydantic",
        "pydantic_settings",
        "fastapi",
        "uvicorn",
        "uvicorn.logging",
        "uvicorn.loops.auto",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.lifespan.on",
        "jinja2",
        "numpy",
        "httpx",
        "tzdata",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "ruff"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# Shown by the bootloader while it unpacks, before Python starts; the text line under the logo
# names each part as it is unpacked, so the start never looks stuck.
splash = Splash(
    "app/web/splash.png",
    binaries=a.binaries,
    datas=a.datas,
    text_pos=(18, 196),
    text_size=10,
    text_color="#87a1b0",
    text_default="Unpacking Pantheon...",
    minify_script=True,
    always_on_top=False,
)

exe = EXE(
    pyz,
    a.scripts,
    splash,
    splash.binaries,
    a.binaries,
    a.datas,
    [],
    name="Pantheon",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,  # a window app: no console behind it
    icon="app/web/pantheon.ico",  # the temple logo; scripts/make_icon.py draws it
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

