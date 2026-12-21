"""Worker-local Windows CPU placement and numeric stage measurements."""

import ctypes
from ctypes import wintypes
from contextlib import contextmanager
import os
import struct
import sys
import time

from maintidoc.assistant.memory_admission import read_process_memory


def performance_ids(raw, threads):
    """One available logical CPU per highest-class physical core, or OS defaults."""
    offset = 0
    cores = {}
    classes = set()
    while offset < len(raw):
        if len(raw) - offset < 8:
            return ()
        size, kind = struct.unpack_from("<II", raw, offset)
        if size < 8 or offset + size > len(raw):
            return ()
        if kind == 0:
            if size < 20:
                return ()
            cpu_id, group, logical, core, _, _, efficiency, flags = struct.unpack_from(
                "<IH6B", raw, offset + 8)
            classes.add(efficiency)
            # Avoid parked CPUs and sets reserved for other processes.
            if not flags & 1 and (not flags & 2 or flags & 4):
                cores.setdefault((efficiency, group, core), cpu_id)
        offset += size
    if len(classes) < 2:
        return ()
    best = max(classes)
    selected = tuple(cpu for (rank, _, _), cpu in cores.items() if rank == best)
    return selected if len(selected) >= threads else ()


def configure_worker(threads):
    """Opt-in before torch import, no global affinity or power-plan changes."""
    requested = os.getenv("MAINTIDOC_CPU_SCHEDULING") == "performance"
    result = {"cpu_performance_requested": int(requested), "cpu_selected_cores": 0}
    if not requested or sys.platform != "win32":
        return result
    try:
        api = ctypes.WinDLL("kernel32", use_last_error=True)
        api.GetCurrentProcess.restype = wintypes.HANDLE
        handle = api.GetCurrentProcess()
        query = api.GetSystemCpuSetInformation
        query.argtypes = [ctypes.c_void_p, wintypes.ULONG, ctypes.POINTER(wintypes.ULONG),
                          wintypes.HANDLE, wintypes.ULONG]
        query.restype = wintypes.BOOL
        size = wintypes.ULONG()
        query(None, 0, ctypes.byref(size), handle, 0)
        if not 0 < size.value <= 1024 * 1024:
            return result
        buffer = ctypes.create_string_buffer(size.value)
        if not query(buffer, len(buffer), ctypes.byref(size), handle, 0):
            return result
        ids = performance_ids(buffer.raw[:size.value], threads)
        if not ids:
            return result
        select = api.SetProcessDefaultCpuSets
        select.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.ULONG), wintypes.ULONG]
        select.restype = wintypes.BOOL
        if select(handle, (wintypes.ULONG * len(ids))(*ids), len(ids)):
            result["cpu_selected_cores"] = len(ids)
    except (OSError, AttributeError, ValueError):
        pass
    return result


def _counters():
    """Process I/O includes cached reads. Page faults include soft faults."""
    values = {}
    faults = read_process_memory().get("worker_page_fault_count")
    if faults is not None:
        values["page_faults"] = faults
    if sys.platform == "win32":
        try:
            api = ctypes.WinDLL("kernel32", use_last_error=True)
            api.GetCurrentProcess.restype = wintypes.HANDLE
            io = (ctypes.c_uint64 * 6)()
            query = api.GetProcessIoCounters
            query.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
            query.restype = wintypes.BOOL
            if query(api.GetCurrentProcess(), ctypes.byref(io)):
                values["read_bytes"] = io[3]
        except (OSError, AttributeError, ValueError):
            pass
    values["cpu_seconds"] = time.process_time()
    return values


@contextmanager
def measure_stage(target, name):
    start = _counters()
    try:
        yield
    finally:
        end = _counters()
        for field in start.keys() & end.keys():
            delta = end[field] - start[field]
            if delta >= 0:
                target[f"{name}_{field}"] = delta
