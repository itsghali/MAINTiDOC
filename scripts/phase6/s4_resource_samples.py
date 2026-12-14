"""Windows host and process counters for the P6-S4 operator probe."""

import ctypes
from ctypes import wintypes
import json
from shutil import which
import subprocess
from threading import Event, Thread
from time import perf_counter

import psutil


GIB = 1024 ** 3
MIN_PHYSICAL = GIB
MIN_COMMIT = 2 * GIB


class PerformanceInfo(ctypes.Structure):
    _fields_ = [('cb', wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in (
            'CommitTotal', 'CommitLimit', 'CommitPeak', 'PhysicalTotal',
            'PhysicalAvailable', 'SystemCache', 'KernelTotal', 'KernelPaged',
            'KernelNonpaged', 'PageSize',
        )
    ] + [(name, wintypes.DWORD) for name in ('HandleCount', 'ProcessCount', 'ThreadCount')]


def memory():
    info = PerformanceInfo()
    get_info = ctypes.WinDLL('psapi', use_last_error=True).GetPerformanceInfo
    get_info.argtypes = [ctypes.POINTER(PerformanceInfo), wintypes.DWORD]
    get_info.restype = wintypes.BOOL
    if not get_info(ctypes.byref(info), ctypes.sizeof(info)):
        raise ctypes.WinError(ctypes.get_last_error())
    return dict(physical_available_bytes=info.PhysicalAvailable * info.PageSize,
                commit_bytes=info.CommitTotal * info.PageSize,
                commit_limit_bytes=info.CommitLimit * info.PageSize,
                commit_available_bytes=(info.CommitLimit - info.CommitTotal) * info.PageSize)


def insufficient(values):
    return (values['physical_available_bytes'] < MIN_PHYSICAL
            or values['commit_available_bytes'] < MIN_COMMIT)


def optional(counter):
    try:
        return counter()
    except (OSError, RuntimeError, ValueError, psutil.Error):
        return None


def process_memory(process):
    info = process.memory_info()
    io = optional(process.io_counters)
    return dict(pid=process.pid, private_bytes=info.private, working_set_bytes=info.wset,
                peak_working_set_bytes=info.peak_wset,
                peak_commit_charge_bytes=info.peak_pagefile, page_faults=info.num_page_faults,
                process_io_read_bytes=io.read_bytes if io else None,
                process_io_write_bytes=io.write_bytes if io else None)


def pagefile():
    swap = psutil.swap_memory()
    return dict(usage_percent=swap.percent, estimated_used_bytes=swap.used, total_bytes=swap.total)


def disk():
    counters = psutil.disk_io_counters(perdisk=True)
    return {name: dict(read_bytes=value.read_bytes, write_bytes=value.write_bytes,
                       read_time_ms=value.read_time, write_time_ms=value.write_time)
            for name, value in counters.items()} or None


def cim_counters():
    """Sample exact pagefile use and disk rates when CIM is available."""
    query = (
        "$ErrorActionPreference='SilentlyContinue'\n"
        "$page=@(Get-CimInstance Win32_PageFileUsage | "
        "Select-Object AllocatedBaseSize,CurrentUsage,PeakUsage)\n"
        "$disk=@(Get-CimInstance Win32_PerfFormattedData_PerfDisk_PhysicalDisk | "
        "Where-Object Name -eq '_Total' | Select-Object DiskReadBytesPersec,DiskWriteBytesPersec)\n"
        "ConvertTo-Json -InputObject @{pagefile_mib=$page; disk_bytes_per_second=$disk} -Compress"
    )
    try:
        raw = subprocess.check_output(
            ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', query],
            stderr=subprocess.DEVNULL, timeout=5, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        result = json.loads(raw)
        return result if any(result.values()) else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def gpu(tool):
    if not tool:
        return None
    try:
        response = subprocess.check_output(
            [tool, '--query-gpu=index,memory.used,memory.total,utilization.gpu',
             '--format=csv,noheader,nounits'],
            stderr=subprocess.DEVNULL, timeout=2, text=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        return [dict(index=int(index), used_mib=int(used), total_mib=int(total), utilization_percent=int(util))
                for index, used, total, util in (line.split(',') for line in response.splitlines())]
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


class Sampler:
    def __init__(self, experiment, child_pid):
        self.experiment = experiment
        self.samples = experiment['resource_samples']
        self.child_pid = child_pid
        self.done = Event()
        self.low = Event()
        self.monitor_error = Event()
        self.started = perf_counter()
        self.nvidia_smi = which('nvidia-smi')
        self.gpu_samples = experiment['gpu_samples']
        self.disk_baseline = optional(disk)
        self.thread = Thread(target=self.collect, daemon=True)
        self.gpu_thread = Thread(target=self.collect_gpu, daemon=True)

    def snapshot(self):
        row = dict(elapsed_seconds=perf_counter() - self.started)
        try:
            host = memory()
        except OSError:
            self.monitor_error.set()
        else:
            row.update(host)
            if insufficient(host):
                self.low.set()
        row['pagefile'] = optional(pagefile)
        now = optional(disk)
        row['disk_delta'] = ({name: {key: value - self.disk_baseline[name][key]
                                    for key, value in counters.items()}
                              for name, counters in now.items() if name in self.disk_baseline}
                             if now and self.disk_baseline else None)
        pid = self.child_pid()
        row['cpu_worker'] = optional(lambda: process_memory(psutil.Process(pid))) if pid else None
        row['ollama_processes'] = [
            optional(lambda: process_memory(process))
            for process in psutil.process_iter(['name'])
            if (process.info['name'] or '').lower() in {'ollama.exe', 'ollama_llama_server.exe', 'llama-server.exe'}
        ]
        self.samples.append(row)

    def collect(self):
        while not self.done.wait(.5):
            self.snapshot()

    def collect_gpu(self):
        while not self.done.is_set():
            started = perf_counter()
            self.gpu_samples.append(dict(elapsed_seconds=started - self.started, gpus=gpu(self.nvidia_smi)))
            self.done.wait(2)

    def __enter__(self):
        self.snapshot()
        if self.samples[-1]['pagefile'] is None or self.disk_baseline is None:
            self.experiment['cim_start'] = cim_counters()
        self.thread.start()
        self.gpu_thread.start()
        return self

    def __exit__(self, *exc):
        self.done.set()
        self.thread.join()
        self.gpu_thread.join()
        self.snapshot()
        if 'cim_start' in self.experiment:
            self.experiment['cim_end'] = cim_counters()
