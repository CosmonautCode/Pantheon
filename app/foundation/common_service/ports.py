"""Free a port at start: stop the program that listens on it (often an old copy of Pantheon).

On Windows the owner is found with ``netstat -ano`` and stopped with ``taskkill /F``; elsewhere
with ``lsof`` and SIGTERM. This process, its parent and the system's own process IDs (0 and 4)
are never stopped. The caller logs what was stopped.
"""

from __future__ import annotations

import os
import re
import signal
import socket
import subprocess
import sys
import time

__all__ = ["free", "is_free", "owners"]

WINDOWS = sys.platform == "win32"
_HIDDEN = subprocess.CREATE_NO_WINDOW if WINDOWS else 0  # no console flash from the exe
_NEVER = {0, 4}
WAIT_S = 3.0


def _run(*args: str) -> str:
    try:
        done = subprocess.run(
            args, capture_output=True, text=True, timeout=10, creationflags=_HIDDEN, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout or ""


def is_free(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        try:
            probe.bind((host, port))
        except OSError:
            return False
        return True


def owners(port: int) -> set[int]:
    """The process IDs that listen on ``port``."""
    if WINDOWS:
        found = set()
        for line in _run("netstat", "-ano", "-p", "TCP").splitlines():
            cols = line.split()
            if len(cols) == 5 and cols[3] == "LISTENING" and cols[1].endswith(f":{port}"):
                found.add(int(cols[4]))
    else:
        found = {int(p) for p in _run("lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t").split()}
    return found - _NEVER - {os.getpid(), os.getppid()}


def _name(pid: int) -> str:
    if WINDOWS:
        first = _run("tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH").strip()
        match = re.match(r'"([^"]+)"', first)
        return match.group(1) if match else "unknown"
    return _run("ps", "-p", str(pid), "-o", "comm=").strip() or "unknown"


def _stop(pid: int) -> None:
    if WINDOWS:
        _run("taskkill", "/PID", str(pid), "/T", "/F")
    else:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass


def free(host: str, port: int) -> list[str]:
    """Stop every program that listens on ``port``, then wait until it can be bound. Returns
    the stopped programs as ``"name (pid)"``; empty when the port was already free."""
    if is_free(host, port):
        return []
    stopped = []
    for pid in sorted(owners(port)):
        stopped.append(f"{_name(pid)} ({pid})")
        _stop(pid)
    end = time.monotonic() + WAIT_S
    while stopped and not is_free(host, port) and time.monotonic() < end:
        time.sleep(0.1)
    return stopped
