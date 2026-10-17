"""Minimal parser subprocess. No credentials inherited; no provider calls.

OS resource limits reduce parser DoS risk, but are not a filesystem/network sandbox.
For hostile files use an isolated non-root container with restricted egress too.
"""

import ctypes
import json
import os
import sys
from ctypes import wintypes
from typing import Any


def _resource_limits(memory_mb: int, cpu_seconds: int) -> int | None:
    if os.name != "nt":
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (memory_mb * 1024 * 1024,) * 2)
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds,) * 2)
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        return None
    return _windows_resource_limits(memory_mb, cpu_seconds)


class _BasicLimits(ctypes.Structure):
    _fields_ = [
        ("process_time", ctypes.c_longlong),
        ("job_time", ctypes.c_longlong),
        ("flags", wintypes.DWORD),
        ("min_ws", ctypes.c_size_t),
        ("max_ws", ctypes.c_size_t),
        ("active", wintypes.DWORD),
        ("affinity", ctypes.c_size_t),
        ("priority", wintypes.DWORD),
        ("scheduling", wintypes.DWORD),
    ]


class _IOCounters(ctypes.Structure):
    _fields_ = [
        (name, ctypes.c_ulonglong)
        for name in ("read_ops", "write_ops", "other_ops", "read_bytes", "write_bytes", "other_bytes")
    ]


class _ExtendedLimits(ctypes.Structure):
    _fields_ = [
        ("basic", _BasicLimits),
        ("io", _IOCounters),
        ("process_memory", ctypes.c_size_t),
        ("job_memory", ctypes.c_size_t),
        ("peak_process", ctypes.c_size_t),
        ("peak_job", ctypes.c_size_t),
    ]


def _windows_kernel() -> Any:
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    return kernel


def _windows_resource_limits(memory_mb: int, cpu_seconds: int) -> int:
    # Windows Job Object enforces committed memory, CPU time and kill-on-close.
    kernel = _windows_kernel()
    handle = kernel.CreateJobObjectW(None, None)
    limits = _ExtendedLimits()
    limits.basic.flags = 0x2 | 0x100 | 0x2000  # PROCESS_TIME | PROCESS_MEMORY | KILL_ON_JOB_CLOSE
    limits.basic.process_time = cpu_seconds * 10_000_000
    limits.process_memory = memory_mb * 1024 * 1024
    if not handle or not kernel.SetInformationJobObject(handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
        raise OSError("Cannot apply parser job limits")
    if not kernel.AssignProcessToJobObject(handle, kernel.GetCurrentProcess()):
        raise OSError("Cannot assign parser job limits")
    return handle  # Keep the Job Object open until the worker exits.


def main() -> None:
    """Apply OS limits and emit only the extracted result or a stable error code."""
    try:
        job_handle = _resource_limits(int(sys.argv[1]), int(sys.argv[2]))
        from src.services.document_extractor import MAX_FILE_SIZE, extract_document

        content = sys.stdin.buffer.read(MAX_FILE_SIZE + 1)
        result = extract_document(content, "document" + sys.argv[3], minimum_characters=int(sys.argv[4]))
        payload = {"result": result.model_dump(mode="json")}
        # Reference retained deliberately; Windows must not close the job early.
        _ = job_handle
    except Exception as exc:
        payload = {"error": getattr(exc, "code", "PARSER_WORKER_FAILED")}
    sys.stdout.buffer.write(json.dumps(payload, ensure_ascii=True).encode("utf-8"))


if __name__ == "__main__":
    main()
