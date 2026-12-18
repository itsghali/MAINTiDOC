"""System commit-memory observation and model admission decisions."""

import ctypes
import sys
from ctypes import wintypes
from dataclasses import dataclass


@dataclass(frozen=True)
class MemorySnapshot:
    commit_total_bytes: int
    commit_limit_bytes: int

    def __post_init__(self):
        if not 0 <= self.commit_total_bytes <= self.commit_limit_bytes:
            raise ValueError("Invalid commit counters")

    @property
    def available_commit_bytes(self):
        return self.commit_limit_bytes - self.commit_total_bytes


class PerformanceInformation(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("CommitTotal", ctypes.c_size_t),
        ("CommitLimit", ctypes.c_size_t),
        ("CommitPeak", ctypes.c_size_t),
        ("PhysicalTotal", ctypes.c_size_t),
        ("PhysicalAvailable", ctypes.c_size_t),
        ("SystemCache", ctypes.c_size_t),
        ("KernelTotal", ctypes.c_size_t),
        ("KernelPaged", ctypes.c_size_t),
        ("KernelNonpaged", ctypes.c_size_t),
        ("PageSize", ctypes.c_size_t),
        ("HandleCount", wintypes.DWORD),
        ("ProcessCount", wintypes.DWORD),
        ("ThreadCount", wintypes.DWORD),
    ]


def read_commit_memory():
    """Return Windows commit counters, or None when unavailable."""
    if sys.platform != "win32":
        return None

    info = PerformanceInformation()
    info.cb = ctypes.sizeof(info)

    try:
        api = ctypes.WinDLL("psapi", use_last_error=True)
        function = api.GetPerformanceInfo
        function.argtypes = [
            ctypes.POINTER(PerformanceInformation),
            wintypes.DWORD,
        ]
        function.restype = wintypes.BOOL

        if not function(ctypes.byref(info), info.cb):
            return None

        if info.PageSize <= 0 or info.CommitLimit <= 0:
            return None

        return MemorySnapshot(
            info.CommitTotal * info.PageSize,
            info.CommitLimit * info.PageSize,
        )
    except (OSError, ValueError, AttributeError):
        return None


def can_admit(snapshot, required_bytes, reserve_bytes):
    """Return True, False, or None when memory cannot be measured."""
    if type(required_bytes) is not int or required_bytes < 0:
        raise ValueError("Invalid required memory")
    if type(reserve_bytes) is not int or reserve_bytes < 0:
        raise ValueError("Invalid memory reserve")

    if snapshot is None:
        return None

    return snapshot.available_commit_bytes >= (
        required_bytes + reserve_bytes
    )
