"""Bound Windows ingestion process trees."""
import os
import ctypes
from ctypes import wintypes as w

_JOB_HANDLE = None


def install_job_guard(memory_limit=4 * 1024**3):
    global _JOB_HANDLE

    if os.name != "nt":
        return False

    if _JOB_HANDLE is not None:
        return True

    class BasicLimits(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_longlong),
            ("PerJobUserTimeLimit", ctypes.c_longlong),
            ("LimitFlags", w.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", w.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", w.DWORD),
            ("SchedulingClass", w.DWORD)
        ]

    class IOCounters(ctypes.Structure):
        _fields_ = [
            (name, ctypes.c_ulonglong)
            for name in (
                "ReadOperationCount",
                "WriteOperationCount",
                "OtherOperationCount",
                "ReadTransferCount",
                "WriteTransferCount",
                "OtherTransferCount"
            )
        ]

    class ExtendedLimits(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", BasicLimits),
            ("IoInfo", IOCounters),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t)
        ]

    k = ctypes.WinDLL("kernel32", use_last_error=True)

    k.CreateJobObjectW.argtypes = [
        ctypes.c_void_p, w.LPCWSTR
    ]
    k.CreateJobObjectW.restype = w.HANDLE

    k.SetInformationJobObject.argtypes = [
        w.HANDLE, ctypes.c_int,
        ctypes.c_void_p, w.DWORD
    ]
    k.SetInformationJobObject.restype = w.BOOL

    k.GetCurrentProcess.argtypes = []
    k.GetCurrentProcess.restype = w.HANDLE

    k.AssignProcessToJobObject.argtypes = [
        w.HANDLE, w.HANDLE
    ]
    k.AssignProcessToJobObject.restype = w.BOOL

    k.CloseHandle.argtypes = [w.HANDLE]
    k.CloseHandle.restype = w.BOOL

    job = k.CreateJobObjectW(None, None)

    if not job:
        return False

    limits = ExtendedLimits()
    limits.BasicLimitInformation.LimitFlags = (
        0x00002000 | 0x00000200
    )
    limits.JobMemoryLimit = memory_limit

    if not k.SetInformationJobObject(
        job, 9, ctypes.byref(limits),
        ctypes.sizeof(limits)
    ):
        k.CloseHandle(job)
        return False

    if not k.AssignProcessToJobObject(
        job, k.GetCurrentProcess()
    ):
        k.CloseHandle(job)
        return False

    _JOB_HANDLE = job
    return True
