"""Tie the engine's life to the app's: when the app ends, even by a crash or a forced close,
Windows ends the engine too (plan 30).

A Windows job object with "kill on job close" holds the child. The app holds the only handle to
the job, so the job closes with the app and Windows ends every process in it. On other systems
this does nothing: the app's shutdown stops the engine.

Module-level state: the job handle, made at the first ``bind``.
"""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

__all__ = ["bind"]

_JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
_KILL_ON_JOB_CLOSE = 0x2000
_PROCESS_SET_QUOTA, _PROCESS_TERMINATE = 0x0100, 0x0001
_job: list[int | None] = [None]


class _Basic(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64),
                ("PerJobUserTimeLimit", ctypes.c_int64), ("LimitFlags", wintypes.DWORD),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                ("SchedulingClass", wintypes.DWORD)]  # fmt: skip


class _Io(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint64) for name in (
        "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
        "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]  # fmt: skip


class _Extended(ctypes.Structure):
    _fields_ = [("BasicLimitInformation", _Basic), ("IoInfo", _Io),
                ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t)]  # fmt: skip


def _kernel() -> ctypes.WinDLL:
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.OpenProcess.restype = wintypes.HANDLE
    return k


def _make_job(k: ctypes.WinDLL) -> int | None:
    job = k.CreateJobObjectW(None, None)
    if not job:
        return None
    info = _Extended()
    info.BasicLimitInformation.LimitFlags = _KILL_ON_JOB_CLOSE
    ok = k.SetInformationJobObject(wintypes.HANDLE(job), _JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
                                   ctypes.byref(info), ctypes.sizeof(info))  # fmt: skip
    return job if ok else None


def bind(pid: int) -> bool:
    """Put the process ``pid`` in the app's job. True when Windows took it."""
    if sys.platform != "win32":
        return False
    k = _kernel()
    if _job[0] is None:
        _job[0] = _make_job(k)
    if _job[0] is None:
        return False
    handle = k.OpenProcess(_PROCESS_SET_QUOTA | _PROCESS_TERMINATE, False, pid)
    if not handle:
        return False
    try:
        return bool(k.AssignProcessToJobObject(wintypes.HANDLE(_job[0]), wintypes.HANDLE(handle)))
    finally:
        k.CloseHandle(wintypes.HANDLE(handle))
