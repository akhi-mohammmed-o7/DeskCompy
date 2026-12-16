# Performance indicators (DeskCompy 1.6.2)

DeskCompy can show up to **two** optional system readings in the small plate
under the buddy, next to the buddy's name and activity. It is not a separate
monitoring app and does not add a dashboard.

## Available metrics

| Metric | Label | Source |
| --- | --- | --- |
| CPU usage (%) | CPU | `psutil.cpu_percent()` (non-blocking) |
| GPU usage (%) | GPU | NVIDIA driver `nvml.dll` when present; otherwise the Windows PDH counter `\GPU Engine(*)\Utilization Percentage` (busiest engine) |
| RAM usage (%) | RAM | `psutil.virtual_memory().percent` |
| VRAM usage (%) | VRAM | NVIDIA driver `nvml.dll` when present; otherwise Windows PDH `\GPU Adapter Memory(*)\Dedicated Usage` divided by `\GPU Adapter Memory(*)\Dedicated Limit` |
| CPU temperature (°C) | CPU temp | `psutil.sensors_temperatures()` when a sensor source exists |
| GPU temperature (°C) | GPU temp | NVIDIA driver `nvml.dll` when present |

## Selection and display

- Choose indicators under **Customize… → Performance indicators**. Pick zero,
  one or two. When two are selected, the other boxes are disabled until one is
  unchecked.
- The selection is saved in `settings.json` as `perf_metrics` (validated on
  load, capped at two, in catalogue order) and restored across restarts.
- Selecting nothing (the default) leaves the plate exactly as before.
- With one or two metrics, the plate adds one small line, for example
  `CPU 23% · RAM 54%`. Labels are short and values are rounded.
- A metric the hardware or driver cannot report shows `n/a`. DeskCompy never
  invents a value and never crashes when a sensor is missing.

## Performance behaviour

- A UI timer samples only the selected metrics every **1.5 seconds**.
- Sampling stops when no metric is selected and when DeskCompy exits; the
  native counter handles are closed on shutdown.
- GPU features are detected lazily on first use; a missing driver or counter
  is not retried in a loop.
- No background service, no extra process, no network request and no telemetry
  are created. Readings are kept in memory only and are never written to
  settings or logs.

## Hardware notes (honest limits)

- **CPU and RAM**: verified on the development machine (Windows, Python
  3.10) with psutil 7.2.2. Without psutil they show `n/a`.
- **GPU usage and VRAM**: verified on the development machine through the
  NVIDIA driver. The Windows PDH fallback for AMD and Intel was implemented
  from the documented Windows counters but **could not be tested on AMD or
  Intel hardware** in this environment. On a machine where those counters are
  missing, GPU/VRAM show `n/a`.
- **GPU temperature**: NVIDIA only (NVML), verified on the development
  machine (38 °C reading observed). AMD and Intel GPU temperatures are
  unavailable and show `n/a`.
- **CPU temperature**: reported as unavailable (`n/a`) on the development
  Windows machine; standard Windows does not expose CPU temperature through
  psutil without an additional sensor provider.

## Tests performed

Headless unit tests in `tests/test_sysmon.py` cover: zero, one and two
selected metrics; the third-selection limit; sorting and validation; graceful
`n/a` behaviour with no sources; a fake psutil, NVML and Windows-counter
source; persistence across restarts; and the Customize dialog limit.
