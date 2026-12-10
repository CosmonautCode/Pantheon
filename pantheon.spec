# Pantheon -> a desktop app (.exe) via PyInstaller (plan 21).
# Build:  uv run --group desktop --group dev pyinstaller pantheon.spec --noconfirm
# Run:    dist/pantheon/pantheon.exe  ->  opens its own window (pywebview), not a browser tab.
#
# The entry point is app/desktop.py: it starts the same servers as app/main.py on a free local port
# and shows them in a window. A built app keeps its data in %LOCALAPPDATA%\Pantheon.
# No .env is bundled: testers enter their own model keys in Settings, so no key ships in the exe.
# Testers need the Microsoft Edge WebView2 runtime (part of Windows 11; a free install on 10).

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

a = Analysis(
    ["app/desktop.py"],
    pathex=["."],
    binaries=[],
    datas=[
        ("LICENSE", "."),  # the licence ships with every copy
        ("app/web", "app/web"),  # the pages, scripts and styles
        ("app/foundation/database_service/migrations", "app/foundation/database_service/migrations"),
        ("app/world/map_service/data", "app/world/map_service/data"),  # the built-in maps
        *collect_data_files("webview"),  # pywebview's own scripts
    ],
    hiddenimports=[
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

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="pantheon",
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

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="pantheon",
)
