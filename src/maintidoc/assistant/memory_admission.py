"""System commit-memory observation and measured model admission decisions.

R1-B: admission is computed from measured incremental commit costs of each
CPU worker component (steady state and transient loading/inference peak),
the components already resident and a minimum remaining commit headroom.
A component is only admitted when, after its transient peak, Windows still
keeps ``headroom`` bytes of commit available. Nothing here allocates memory.
"""

import ctypes
import json
import os
import sys
import threading
from ctypes import wintypes
from dataclasses import dataclass, field

GIB = 1024 ** 3
MIB = 1024 ** 2


@dataclass(frozen=True)
class MemorySnapshot:
    commit_total_bytes: int
    commit_limit_bytes: int
    physical_available_bytes: int | None = None
    physical_total_bytes: int | None = None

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


def read_system_memory():
    """Return Windows commit and physical counters, or None when unavailable."""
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
            info.PhysicalAvailable * info.PageSize,
            info.PhysicalTotal * info.PageSize,
        )
    except (OSError, ValueError, AttributeError):
        return None



class ProcessMemoryCounters(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in (
            "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
            "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
            "PagefileUsage", "PeakPagefileUsage", "PrivateUsage",
        )]


def read_process_memory():
    """Current worker only; cumulative page faults are not necessarily disk I/O."""
    if sys.platform != "win32":
        return {}
    try:
        info = ProcessMemoryCounters()
        info.cb = ctypes.sizeof(info)
        handle = ctypes.WinDLL("kernel32").GetCurrentProcess
        handle.restype = wintypes.HANDLE
        query = ctypes.WinDLL("psapi").GetProcessMemoryInfo
        query.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessMemoryCounters), wintypes.DWORD]
        query.restype = wintypes.BOOL
        if not query(handle(), ctypes.byref(info), info.cb):
            return {}
        return dict(worker_private_bytes=info.PrivateUsage, worker_working_set_bytes=info.WorkingSetSize,
                    worker_peak_commit_bytes=info.PeakPagefileUsage, worker_page_fault_count=info.PageFaultCount)
    except (OSError, ValueError, AttributeError):
        return {}


def read_commit_memory():
    """Backward-compatible name: Windows commit counters, or None."""
    return read_system_memory()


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


@dataclass(frozen=True)
class ComponentCost:
    """Measured incremental commit of one component inside the CPU worker.

    ``steady`` stays committed while resident. ``load_peak`` and
    ``infer_peak`` are the additional transient commit above ``steady``
    observed while loading / running one representative inference.
    """

    steady: int
    load_peak: int
    infer_peak: int

    def __post_init__(self):
        for value in (self.steady, self.load_peak, self.infer_peak):
            if type(value) is not int or value < 0:
                raise ValueError("Invalid component cost")


# R1-B measured defaults (MiB), CPU fp32, torch 2.14.1+cu132 imported with
# CUDA_VISIBLE_DEVICES=-1, 8 intra-op threads. Evidence (private bytes /
# PeakPagefileUsage per stage): data/phase7/s2/recovery/r1b-20261220T114729Z/
# memory/probe-full.json and probe-heapmin.json. Observed increments:
#   torch_runtime +1515 steady; bge +3360 steady (+50 load peak, +8 infer);
#   reranker +2475..2484 steady (+9 load, +75 infer on 25 short pairs);
#   clip_text +625 steady (+480 load peak, ~0 infer);
#   qwen_runner (llama-server, all layers in VRAM) 7751 private, 194 working set;
#   8351 private peak during generation (live run r1b-live-20261220T121545Z).
# Values are rounded UP to the next 64 MiB; reranker inference is reserved at
# 256 MiB because production pairs can be longer than the probe pairs.
MEASURED_COSTS_MIB = {
    "torch_runtime": (1536, 64, 0),
    "bge": (3392, 64, 64),
    "reranker": (2496, 64, 256),
    "clip_text": (640, 512, 64),
    # R10: fp16 reranker on CUDA inside the text worker. WDDM charges device
    # allocations to system commit (R9-B: lean loader 4.6 GB host private for a
    # whole process incl. ~1.5 GB torch runtime). Increment over torch_runtime,
    # including the CUDA context, rounded up. Recalibrate with the costs file.
    "reranker_cuda": (3200, 256, 256),
    # External Ollama llama-server runner (Qwen): WDDM backs device
    # allocations with system commit although the weights live in VRAM.
    # Live R1-B run: 7751 MiB idle-resident, 8351 MiB peak during generation.
    "qwen_runner": (7808, 256, 640),
}

COST_FILE_VARIABLE = "MAINTIDOC_MEMORY_COSTS_FILE"
HEADROOM_VARIABLE = "MAINTIDOC_MEMORY_HEADROOM_GB"
DEFAULT_HEADROOM_GB = 2.5
HEADROOM_BOUNDS_GB = (2.0, 8.0)

# Fixed, documentary-independent residency priority. The query encoder is
# required for any retrieval; the reranker improves ranking but already has a
# documented degraded route; the CPU visual-text encoder is optional and only
# requested for visual wording.
REQUIRED_COMPONENTS = ("torch_runtime", "bge")
PRIORITY = ("torch_runtime", "bge", "reranker", "clip_text", "qwen_runner")


def _costs_from_mib(table):
    return {name: ComponentCost(*(int(v) * MIB for v in values)) for name, values in table.items()}


def load_costs(environ=None):
    """Measured defaults, optionally replaced by a local calibration file."""
    env = os.environ if environ is None else environ
    table = dict(MEASURED_COSTS_MIB)
    path = env.get(COST_FILE_VARIABLE)
    if path:
        try:
            with open(path, encoding="utf-8") as handle:
                data = json.load(handle)
            for name, values in data["components_mib"].items():
                if name not in table:
                    raise ValueError("Unknown component")
                if (not isinstance(values, list) or len(values) != 3
                        or any(type(v) is not int or not 0 <= v <= 65536 for v in values)):
                    raise ValueError("Invalid component cost")
                table[name] = tuple(values)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            raise ValueError("INVALID_MEMORY_COSTS") from None
    return _costs_from_mib(table)


def headroom_bytes(environ=None):
    env = os.environ if environ is None else environ
    raw = env.get(HEADROOM_VARIABLE)
    if raw is None:
        return int(DEFAULT_HEADROOM_GB * GIB)
    try:
        value = float(raw)
    except ValueError:
        raise ValueError("INVALID_MEMORY_HEADROOM") from None
    low, high = HEADROOM_BOUNDS_GB
    if not low <= value <= high:
        raise ValueError("INVALID_MEMORY_HEADROOM")
    return int(value * GIB)


@dataclass(frozen=True)
class AdmissionDecision:
    admitted: bool
    component: str
    phase: str
    required_bytes: int
    available_bytes: int | None
    headroom_bytes: int
    measured: bool

    @property
    def deficit_bytes(self):
        if self.available_bytes is None:
            return 0
        return max(0, self.required_bytes + self.headroom_bytes - self.available_bytes)

    def public(self):
        return dict(admitted=self.admitted, component=self.component, phase=self.phase,
                    required_mib=round(self.required_bytes / MIB, 1),
                    available_mib=None if self.available_bytes is None else round(self.available_bytes / MIB, 1),
                    headroom_mib=round(self.headroom_bytes / MIB, 1),
                    deficit_mib=round(self.deficit_bytes / MIB, 1), measured=self.measured)


def admit(component, phase, snapshot, *, costs=None, headroom=None):
    """Decide one expensive allocation.

    ``phase`` is ``load`` (component not yet resident: steady + load peak)
    or ``infer`` (component resident: inference transient only). When memory
    cannot be measured the decision is admitted but marked unmeasured, which
    preserves the previous behaviour on platforms without the counters.
    """
    costs = load_costs() if costs is None else costs
    headroom = headroom_bytes() if headroom is None else headroom
    if component not in costs or phase not in {"load", "infer"}:
        raise ValueError("INVALID_ADMISSION")
    cost = costs[component]
    required = cost.steady + cost.load_peak if phase == "load" else cost.infer_peak
    if snapshot is None:
        return AdmissionDecision(True, component, phase, required, None, headroom, False)
    available = snapshot.available_commit_bytes
    return AdmissionDecision(available >= required + headroom, component, phase,
                             required, available, headroom, True)


@dataclass(frozen=True)
class ResidencyPlan:
    """What the CPU worker can hold given current commit and residents."""

    mode: str  # full | staged | unavailable | unmeasured
    load: tuple
    skip: tuple
    available_bytes: int | None
    headroom_bytes: int
    required_full_bytes: int
    residents: tuple = field(default_factory=tuple)

    @property
    def full_deficit_bytes(self):
        if self.available_bytes is None:
            return 0
        return max(0, self.required_full_bytes + self.headroom_bytes - self.available_bytes)

    def public(self):
        return dict(mode=self.mode, load=list(self.load), skip=list(self.skip),
                    residents=list(self.residents),
                    available_mib=None if self.available_bytes is None else round(self.available_bytes / MIB, 1),
                    headroom_mib=round(self.headroom_bytes / MIB, 1),
                    required_full_mib=round(self.required_full_bytes / MIB, 1),
                    full_deficit_mib=round(self.full_deficit_bytes / MIB, 1))


def plan_residency(snapshot, wanted, *, residents=(), costs=None, headroom=None):
    """Greedy, priority-ordered plan; never schedules beyond the headroom.

    Components are loaded one at a time, so the transient load peak of one
    component only needs to fit on top of the steady cost of those before it.
    The final inference transient of the largest resident is also reserved.
    """
    costs = load_costs() if costs is None else costs
    headroom = headroom_bytes() if headroom is None else headroom
    residents = tuple(name for name in PRIORITY if name in set(residents))
    wanted = [name for name in PRIORITY if name in set(wanted) and name not in residents]
    if any(name not in costs for name in wanted):
        raise ValueError("INVALID_ADMISSION")
    required_full = 0
    steady = 0
    for name in wanted:
        required_full = max(required_full, steady + costs[name].steady + costs[name].load_peak)
        steady += costs[name].steady
    infer_reserve = max([costs[n].infer_peak for n in (*residents, *wanted)] or [0])
    required_full = max(required_full, steady + infer_reserve)
    if snapshot is None:
        return ResidencyPlan("unmeasured", tuple(wanted), (), None, headroom, required_full, residents)
    available = snapshot.available_commit_bytes
    load, skip = [], []
    used = 0
    for name in wanted:
        cost = costs[name]
        reserve = max([costs[n].infer_peak for n in (*residents, *load, name)] or [0])
        fits = available - used - cost.steady - max(cost.load_peak, reserve) >= headroom
        # An optional component is never loaded while a required one is missing.
        required_missing = any(r in skip for r in REQUIRED_COMPONENTS)
        if fits and not required_missing:
            load.append(name)
            used += cost.steady
        else:
            skip.append(name)
    required_present = all(name in residents or name in load
                           for name in REQUIRED_COMPONENTS if name in costs)
    if not skip:
        mode = "full"
    elif required_present:
        mode = "staged"
    else:
        mode = "unavailable"
    return ResidencyPlan(mode, tuple(load), tuple(skip), available, headroom, required_full, residents)


class AdmissionGate:
    """Serialize expensive allocations inside one process (no races)."""

    def __init__(self):
        self._lock = threading.Lock()

    def __enter__(self):
        self._lock.acquire()
        return self

    def __exit__(self, *exc):
        self._lock.release()
        return False


ALLOCATION_GATE = AdmissionGate()
