"""A port held by another program is freed at start; this process is never stopped."""

from __future__ import annotations

import socket
import subprocess
import sys
import time

from app.foundation.common_service import ports

HOST = "127.0.0.1"
HOLDER = (
    "import socket, sys, time\n"
    "s = socket.socket(); s.bind(('127.0.0.1', 0)); s.listen()\n"
    "print(s.getsockname()[1], flush=True)\n"
    "time.sleep(120)\n"
)


def test_a_free_port_is_left_alone():
    with socket.socket() as probe:
        probe.bind((HOST, 0))
        port = probe.getsockname()[1]
    assert ports.free(HOST, port) == []


def test_the_program_that_holds_the_port_is_stopped_and_the_port_freed():
    holder = subprocess.Popen([sys.executable, "-c", HOLDER], stdout=subprocess.PIPE, text=True)
    try:
        port = int(holder.stdout.readline())
        owner = ports.owners(port)  # the venv's python.exe may run the real one as a child
        assert len(owner) == 1
        stopped = ports.free(HOST, port)
        assert len(stopped) == 1 and stopped[0].endswith(f"({owner.pop()})")  # "name (pid)"
        assert holder.wait(timeout=10) is not None
        assert ports.is_free(HOST, port)
    finally:
        if holder.poll() is None:
            holder.kill()


def test_this_process_is_never_stopped_for_its_own_port():
    with socket.socket() as own:
        own.bind((HOST, 0))
        own.listen()
        port = own.getsockname()[1]
        time.sleep(0.2)
        assert ports.owners(port) == set()
        assert ports.free(HOST, port) == []  # nothing else to stop; this process lives on
