"""Small, local system-performance sampler for the perch plate.

Six optional metrics are offered: CPU, GPU, RAM, VRAM, CPU temperature and
GPU temperature.  The user may pick at most two.  Nothing here touches the
network, writes a file, or starts a background process: a UI timer calls
:meth:`SystemSampler.sample` every 1.5 seconds while metrics are selected.

Readings are never invented.  When a source is missing (no psutil, no GPU
counters, no temperature sensor) the metric is reported as ``None`` and the
interface shows ``n/a``.  CPU and RAM use psutil when it is installed; GPU
utilization and dedicated VRAM use Windows PDH counters; NVIDIA readings come
from the installed driver through nvml.dll when present.
"""

from __future__ import annotations

import ctypes
import logging
import math
import sys
from dataclasses import dataclass

log = logging.getLogger("lumen.sysmon")


@dataclass(frozen=True)
class MetricSpec:
    key: str
    label: str
    unit: str
    detail: str


PERF_METRICS: tuple[MetricSpec, ...] = (
    MetricSpec("cpu", "CPU", "%", "Total processor time used."),
    MetricSpec("gpu", "GPU", "%", "Busiest graphics engine reported by the driver."),
    MetricSpec("ram", "RAM", "%", "System memory in use."),
    MetricSpec("vram", "VRAM", "%", "Dedicated video memory in use."),
    MetricSpec("cpu_temp", "CPU temp", "°C", "Needs a readable CPU temperature sensor."),
    MetricSpec("gpu_temp", "GPU temp", "°C", "NVIDIA driver readings where available."),
)

METRIC_KEYS: tuple[str, ...] = tuple(spec.key for spec in PERF_METRICS)
BY_KEY: dict[str, MetricSpec] = {spec.key: spec for spec in PERF_METRICS}

# The initial user-facing limit.  Kept as a parameter on normalise_metrics so a
# later release can raise it without touching stored validation.
MAX_SELECTED_METRICS = 2
DEFAULT_REFRESH_SECONDS = 1.5


def normalise_metrics(
    values: object, *, limit: int = MAX_SELECTED_METRICS
) -> list[str]:
    """Known metric keys in catalogue order, deduplicated and capped."""
    if not isinstance(values, (list, tuple)):
        return []
    wanted = {value for value in values if isinstance(value, str) and value in BY_KEY}
    ordered = [key for key in METRIC_KEYS if key in wanted]
    return ordered[: max(0, int(limit))]


def metric_label(key: str) -> str:
    spec = BY_KEY.get(key)
    return spec.label if spec is not None else ""


def format_value(key: str, value: float | None) -> str:
    """Human-readable value, or ``n/a`` when the hardware did not report."""
    spec = BY_KEY.get(key)
    if spec is None:
        return ""
    if value is None or isinstance(value, bool):
        return "n/a"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "n/a"
    if not math.isfinite(number):
        return "n/a"
    if spec.unit == "%":
        return f"{int(round(max(0.0, min(100.0, number))))}%"
    return f"{int(round(number))}{spec.unit}"


def format_line(keys: list[str], values: dict[str, float | None]) -> str:
    """One short line for the plate, e.g. ``CPU 23% · RAM 54%``."""
    selected = list(keys) if isinstance(keys, (list, tuple)) else []
    parts: list[str] = []
    for key in normalise_metrics(selected, limit=len(METRIC_KEYS)):
        spec = BY_KEY[key]
        parts.append(f"{spec.label} {format_value(key, values.get(key))}")
    return " · ".join(parts)


def _clamp_percent(value: object) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return max(0.0, min(100.0, number))


# ---------------------------------------------------------------------------
# Windows GPU utilisation and VRAM through PDH performance counters
# ---------------------------------------------------------------------------

_PDH_FMT_DOUBLE = 0x00000200
_PDH_MORE_DATA = 0x800007D2


class _PdhValueUnion(ctypes.Union):
    _fields_ = [("longValue", ctypes.c_long), ("doubleValue", ctypes.c_double)]


class _PdhFmtCounterValue(ctypes.Structure):
    _fields_ = [("CStatus", ctypes.c_ulong), ("value", _PdhValueUnion)]


class _PdhFmtCounterValueItem(ctypes.Structure):
    _fields_ = [
        ("szName", ctypes.c_wchar_p),
        ("FmtValue", _PdhFmtCounterValue),
    ]


class _WindowsGpu:
    """Wildcard PDH counters for GPU engines and adapter memory."""

    def __init__(self) -> None:
        self._pdh = None
        self._queries: dict[str, tuple[ctypes.c_void_p, ctypes.c_void_p] | None] = {}
        if sys.platform != "win32":
            return
        try:
            pdh = ctypes.WinDLL("pdh")
            pdh.PdhOpenQueryW.argtypes = [
                ctypes.c_wchar_p,
                ctypes.c_size_t,
                ctypes.POINTER(ctypes.c_void_p),
            ]
            pdh.PdhOpenQueryW.restype = ctypes.c_ulong
            pdh.PdhCloseQuery.argtypes = [ctypes.c_void_p]
            pdh.PdhCloseQuery.restype = ctypes.c_ulong
            pdh.PdhCollectQueryData.argtypes = [ctypes.c_void_p]
            pdh.PdhCollectQueryData.restype = ctypes.c_ulong
            pdh.PdhGetFormattedCounterArrayW.argtypes = [
                ctypes.c_void_p,
                ctypes.c_ulong,
                ctypes.POINTER(ctypes.c_ulong),
                ctypes.POINTER(ctypes.c_ulong),
                ctypes.c_void_p,
            ]
            pdh.PdhGetFormattedCounterArrayW.restype = ctypes.c_ulong
            for name in ("PdhAddEnglishCounterW", "PdhAddCounterW"):
                try:
                    add = getattr(pdh, name)
                except AttributeError:
                    continue
                add.argtypes = [
                    ctypes.c_void_p,
                    ctypes.c_wchar_p,
                    ctypes.c_size_t,
                    ctypes.POINTER(ctypes.c_void_p),
                ]
                add.restype = ctypes.c_ulong
            self._pdh = pdh
        except Exception:
            log.info("Windows performance counters are not available")
            self._pdh = None

    def _pair(self, key: str, path: str):
        if self._pdh is None:
            return None
        if key in self._queries:
            return self._queries[key]
        query = ctypes.c_void_p()
        counter = ctypes.c_void_p()
        try:
            if self._pdh.PdhOpenQueryW(None, 0, ctypes.byref(query)) != 0:
                raise OSError("PdhOpenQueryW failed")
            add = getattr(self._pdh, "PdhAddEnglishCounterW", None) or self._pdh.PdhAddCounterW
            if add(query, path, 0, ctypes.byref(counter)) != 0:
                self._pdh.PdhCloseQuery(query)
                raise OSError(f"counter missing: {key}")
            self._queries[key] = (query, counter)
        except Exception:
            log.debug("GPU counter unavailable: %s", key)
            self._queries[key] = None
        return self._queries[key]

    def _values(self, key: str, path: str) -> list[tuple[str, float]] | None:
        pair = self._pair(key, path)
        if pair is None or self._pdh is None:
            return None
        query, counter = pair
        try:
            if self._pdh.PdhCollectQueryData(query) != 0:
                return None
            size = ctypes.c_ulong(0)
            count = ctypes.c_ulong(0)
            status = self._pdh.PdhGetFormattedCounterArrayW(
                counter, _PDH_FMT_DOUBLE, ctypes.byref(size), ctypes.byref(count), None
            )
            if status != _PDH_MORE_DATA or size.value == 0 or size.value > 32 * 1024 * 1024:
                return None
            buffer = ctypes.create_string_buffer(size.value)
            status = self._pdh.PdhGetFormattedCounterArrayW(
                counter,
                _PDH_FMT_DOUBLE,
                ctypes.byref(size),
                ctypes.byref(count),
                buffer,
            )
            if status != 0:
                return None
            items = ctypes.cast(buffer, ctypes.POINTER(_PdhFmtCounterValueItem))
            result: list[tuple[str, float]] = []
            for index in range(count.value):
                item = items[index]
                value = item.FmtValue
                if value.CStatus != 0:
                    continue
                number = float(value.value.doubleValue)
                if math.isfinite(number):
                    result.append((item.szName or "", number))
            return result
        except Exception:
            log.debug("GPU counter read failed: %s", key)
            return None

    def utilization(self) -> float | None:
        values = self._values("gpu_util", r"\GPU Engine(*)\Utilization Percentage")
        if not values:
            return None
        return _clamp_percent(max(number for _name, number in values))

    def memory_percent(self) -> float | None:
        used = self._values("vram_used", r"\GPU Adapter Memory(*)\Dedicated Usage")
        limit = self._values("vram_limit", r"\GPU Adapter Memory(*)\Dedicated Limit")
        if not used or not limit:
            return None
        limits = {name: number for name, number in limit if number > 0}
        best: float | None = None
        for name, number in used:
            total = limits.get(name)
            if total is None or number < 0:
                continue
            share = _clamp_percent(number / total * 100.0)
            if share is not None and (best is None or share > best):
                best = share
        return best

    def close(self) -> None:
        if self._pdh is None:
            return
        for pair in self._queries.values():
            if pair is not None:
                try:
                    self._pdh.PdhCloseQuery(pair[0])
                except Exception:
                    pass
        self._queries.clear()


# ---------------------------------------------------------------------------
# NVIDIA driver readings through nvml.dll (optional, local)
# ---------------------------------------------------------------------------


class _NvmlUtilization(ctypes.Structure):
    _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]


class _NvmlMemory(ctypes.Structure):
    _fields_ = [
        ("total", ctypes.c_ulonglong),
        ("free", ctypes.c_ulonglong),
        ("used", ctypes.c_ulonglong),
    ]


class _Nvml:
    """First NVIDIA device's utilization, dedicated memory and temperature."""

    def __init__(self) -> None:
        self._lib = None
        self._handle = None
        if sys.platform != "win32":
            return
        try:
            lib = ctypes.CDLL("nvml.dll")
            lib.nvmlInit_v2.restype = ctypes.c_int
            if lib.nvmlInit_v2() != 0:
                return
            handle = ctypes.c_void_p()
            lib.nvmlDeviceGetHandleByIndex_v2.argtypes = [
                ctypes.c_uint,
                ctypes.POINTER(ctypes.c_void_p),
            ]
            lib.nvmlDeviceGetHandleByIndex_v2.restype = ctypes.c_int
            lib.nvmlShutdown.argtypes = []
            lib.nvmlShutdown.restype = ctypes.c_int
            lib.nvmlDeviceGetUtilizationRates.argtypes = [
                ctypes.c_void_p,
                ctypes.POINTER(_NvmlUtilization),
            ]
            lib.nvmlDeviceGetUtilizationRates.restype = ctypes.c_int
            lib.nvmlDeviceGetMemoryInfo.argtypes = [
                ctypes.c_void_p,
                ctypes.POINTER(_NvmlMemory),
            ]
            lib.nvmlDeviceGetMemoryInfo.restype = ctypes.c_int
            lib.nvmlDeviceGetTemperature.argtypes = [
                ctypes.c_void_p,
                ctypes.c_uint,
                ctypes.POINTER(ctypes.c_uint),
            ]
            lib.nvmlDeviceGetTemperature.restype = ctypes.c_int
            if lib.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(handle)) != 0:
                try:
                    lib.nvmlShutdown()
                except Exception:
                    pass
                return
            self._lib = lib
            self._handle = handle
        except Exception:
            log.info("NVIDIA driver readings are not available")
            self._lib = None

    @property
    def available(self) -> bool:
        return self._lib is not None and self._handle is not None

    def utilization(self) -> float | None:
        if not self.available:
            return None
        try:
            rates = _NvmlUtilization()
            code = self._lib.nvmlDeviceGetUtilizationRates(self._handle, ctypes.byref(rates))
            return _clamp_percent(rates.gpu) if code == 0 else None
        except Exception:
            return None

    def memory_percent(self) -> float | None:
        if not self.available:
            return None
        try:
            memory = _NvmlMemory()
            code = self._lib.nvmlDeviceGetMemoryInfo(self._handle, ctypes.byref(memory))
            if code != 0 or memory.total <= 0:
                return None
            return _clamp_percent(memory.used / memory.total * 100.0)
        except Exception:
            return None

    def temperature(self) -> float | None:
        if not self.available:
            return None
        try:
            celsius = ctypes.c_uint()
            code = self._lib.nvmlDeviceGetTemperature(
                self._handle, ctypes.c_uint(0), ctypes.byref(celsius)
            )
            if code != 0:
                return None
            value = float(celsius.value)
            return value if 0.0 <= value <= 150.0 else None
        except Exception:
            return None

    def close(self) -> None:
        if self._lib is not None:
            try:
                shutdown = getattr(self._lib, "nvmlShutdown", None)
                if shutdown is not None:
                    shutdown()
            except Exception:
                pass
        self._lib = None
        self._handle = None


# ---------------------------------------------------------------------------
# The sampler
# ---------------------------------------------------------------------------


class SystemSampler:
    """Reads only the selected metrics, lazily, with graceful unavailability."""

    def __init__(
        self,
        *,
        psutil_module="auto",
        nvml="auto",
        windows_gpu="auto",
    ) -> None:
        self._psutil_arg = psutil_module
        self._psutil = None
        self._psutil_checked = False
        self._nvml_arg = nvml
        self._nvml: _Nvml | None = None
        self._nvml_checked = False
        self._windows_gpu_arg = windows_gpu
        self._windows_gpu: _WindowsGpu | None = None
        self._windows_gpu_checked = False

    def _get_psutil(self):
        if not self._psutil_checked:
            self._psutil_checked = True
            if self._psutil_arg == "auto":
                try:
                    import psutil as module  # type: ignore[import-not-found]
                except Exception:
                    log.info("psutil is not installed; CPU and RAM readings are unavailable")
                    self._psutil = None
                else:
                    self._psutil = module
            else:
                self._psutil = self._psutil_arg
        return self._psutil

    def _get_nvml(self):
        if not self._nvml_checked:
            self._nvml_checked = True
            if self._nvml_arg == "auto":
                self._nvml = _Nvml()
            else:
                self._nvml = self._nvml_arg
        return self._nvml

    def _get_windows_gpu(self):
        if not self._windows_gpu_checked:
            self._windows_gpu_checked = True
            if self._windows_gpu_arg == "auto":
                self._windows_gpu = _WindowsGpu()
            else:
                self._windows_gpu = self._windows_gpu_arg
        return self._windows_gpu

    # --- reading ---------------------------------------------------------

    def _cpu(self) -> float | None:
        module = self._get_psutil()
        if module is None:
            return None
        return _clamp_percent(module.cpu_percent(interval=None))

    def _ram(self) -> float | None:
        module = self._get_psutil()
        if module is None:
            return None
        return _clamp_percent(module.virtual_memory().percent)

    def _gpu(self) -> float | None:
        nvml = self._get_nvml()
        if nvml is not None:
            try:
                reading = nvml.utilization()
            except Exception:
                reading = None
            if reading is not None:
                return reading
        gpu = self._get_windows_gpu()
        if gpu is None:
            return None
        return gpu.utilization()

    def _vram(self) -> float | None:
        nvml = self._get_nvml()
        if nvml is not None:
            try:
                reading = nvml.memory_percent()
            except Exception:
                reading = None
            if reading is not None:
                return reading
        gpu = self._get_windows_gpu()
        if gpu is None:
            return None
        return gpu.memory_percent()

    def _cpu_temp(self) -> float | None:
        module = self._get_psutil()
        if module is None:
            return None
        sensors = getattr(module, "sensors_temperatures", None)
        if sensors is None:
            return None
        try:
            groups = sensors() or {}
        except Exception:
            return None
        for names in (("coretemp", "k10temp", "cpu_thermal", "zenpower"), ()):
            candidates = (
                [groups[name] for name in names if name in groups]
                if names
                else list(groups.values())
            )
            for entries in candidates:
                for entry in entries:
                    try:
                        value = float(entry.current)
                    except (AttributeError, TypeError, ValueError):
                        continue
                    if 0.0 < value < 150.0:
                        return value
        return None

    def _gpu_temp(self) -> float | None:
        nvml = self._get_nvml()
        if nvml is None:
            return None
        try:
            return nvml.temperature()
        except Exception:
            return None

    def _read(self, key: str) -> float | None:
        if key == "cpu":
            return self._cpu()
        if key == "ram":
            return self._ram()
        if key == "gpu":
            return self._gpu()
        if key == "vram":
            return self._vram()
        if key == "cpu_temp":
            return self._cpu_temp()
        if key == "gpu_temp":
            return self._gpu_temp()
        return None

    def prime(self, keys: object) -> dict[str, float | None]:
        """One warm-up read so rate counters have a baseline."""
        return self.sample(keys)

    def sample(self, keys: object) -> dict[str, float | None]:
        values = list(keys) if isinstance(keys, (list, tuple)) else []
        selected = normalise_metrics(values, limit=len(METRIC_KEYS))
        result: dict[str, float | None] = {key: None for key in selected}
        for key in selected:
            try:
                result[key] = self._read(key)
            except Exception:
                log.debug("Reading %s failed", key)
                result[key] = None
        return result

    def close(self) -> None:
        for closer in (
            lambda: self._nvml.close() if self._nvml is not None else None,
            lambda: self._windows_gpu.close() if self._windows_gpu is not None else None,
        ):
            try:
                closer()
            except Exception:
                pass
