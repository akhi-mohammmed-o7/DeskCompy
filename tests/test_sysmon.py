"""Performance indicators: selection rules, graceful unavailability, settings."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import settings_store  # noqa: E402
import sysmon  # noqa: E402
from settings_store import Settings, load_settings  # noqa: E402

_APP = None


class FakePsutil:
    def __init__(self, cpu=12.34, ram=45.6, temps=None):
        self._cpu = cpu
        self._ram = ram
        self._temps = temps

    def cpu_percent(self, interval=None):
        return self._cpu

    def virtual_memory(self):
        return type("VM", (), {"percent": self._ram})()

    def sensors_temperatures(self):
        return self._temps or {}


class FakeNvml:
    def __init__(self, util=33.0, mem=10.5, temp=62.0):
        self.util = util
        self.mem = mem
        self.temp = temp
        self.closed = False

    def utilization(self):
        return self.util

    def memory_percent(self):
        return self.mem

    def temperature(self):
        return self.temp

    def close(self):
        self.closed = True


class FakeWindowsGpu:
    def __init__(self, util=77.0, mem=40.0):
        self.util = util
        self.mem = mem
        self.closed = False

    def utilization(self):
        return self.util

    def memory_percent(self):
        return self.mem

    def close(self):
        self.closed = True


class SelectionTests(unittest.TestCase):
    def test_catalogue_offers_six_metrics(self) -> None:
        self.assertEqual(
            set(sysmon.METRIC_KEYS),
            {"cpu", "gpu", "ram", "vram", "cpu_temp", "gpu_temp"},
        )
        self.assertEqual(sysmon.MAX_SELECTED_METRICS, 2)

    def test_normalise_caps_deduplicates_and_orders(self) -> None:
        self.assertEqual(sysmon.normalise_metrics(None), [])
        self.assertEqual(sysmon.normalise_metrics("cpu"), [])
        self.assertEqual(
            sysmon.normalise_metrics(["ram", "cpu", "ram", "gpu", "bogus"]),
            ["cpu", "gpu"],
        )
        self.assertEqual(sysmon.normalise_metrics(["gpu_temp"]), ["gpu_temp"])
        self.assertEqual(sysmon.normalise_metrics(["ram", "cpu", "gpu"], limit=3), ["cpu", "gpu", "ram"])

    def test_formatting(self) -> None:
        self.assertEqual(sysmon.format_value("cpu", 23.6), "24%")
        self.assertEqual(sysmon.format_value("cpu", 250.0), "100%")
        self.assertEqual(sysmon.format_value("cpu_temp", 57.4), "57°C")
        self.assertEqual(sysmon.format_value("gpu_temp", None), "n/a")
        self.assertEqual(sysmon.format_value("ram", float("nan")), "n/a")
        self.assertEqual(sysmon.format_value("unknown", 1), "")
        self.assertEqual(
            sysmon.format_line(["cpu", "ram"], {"cpu": 23.0, "ram": None}),
            "CPU 23% · RAM n/a",
        )
        self.assertEqual(sysmon.format_line([], {}), "")


class SamplerTests(unittest.TestCase):
    def test_readings_from_supported_sources(self) -> None:
        psutil = FakePsutil(
            cpu=21.0,
            ram=55.5,
            temps={"coretemp": [type("T", (), {"current": 57.4})()]},
        )
        nvml = FakeNvml(util=33.0, mem=10.5, temp=62.0)
        windows_gpu = FakeWindowsGpu()
        sampler = sysmon.SystemSampler(
            psutil_module=psutil, nvml=nvml, windows_gpu=windows_gpu
        )
        values = sampler.sample(sysmon.METRIC_KEYS)
        self.assertEqual(values["cpu"], 21.0)
        self.assertEqual(values["ram"], 55.5)
        self.assertEqual(values["gpu"], 33.0)  # NVML wins when available
        self.assertEqual(values["vram"], 10.5)
        self.assertEqual(values["cpu_temp"], 57.4)
        self.assertEqual(values["gpu_temp"], 62.0)
        sampler.close()
        self.assertTrue(nvml.closed)

    def test_vendor_agnostic_gpu_falls_back_to_windows_counters(self) -> None:
        nvml = FakeNvml(util=None, mem=None, temp=None)
        windows_gpu = FakeWindowsGpu(util=66.0, mem=41.0)
        sampler = sysmon.SystemSampler(
            psutil_module=FakePsutil(), nvml=nvml, windows_gpu=windows_gpu
        )
        values = sampler.sample(["gpu", "vram", "gpu_temp"])
        self.assertEqual(values["gpu"], 66.0)
        self.assertEqual(values["vram"], 41.0)
        self.assertIsNone(values["gpu_temp"])

    def test_unavailable_sources_show_none_not_fake_values(self) -> None:
        sampler = sysmon.SystemSampler(
            psutil_module=None, nvml=None, windows_gpu=None
        )
        values = sampler.sample(sysmon.METRIC_KEYS)
        self.assertTrue(all(value is None for value in values.values()))
        line = sysmon.format_line(["cpu", "gpu_temp"], values)
        self.assertEqual(line, "CPU n/a · GPU temp n/a")
        sampler.close()

    def test_only_selected_metrics_are_sampled(self) -> None:
        sampler = sysmon.SystemSampler(
            psutil_module=FakePsutil(), nvml=None, windows_gpu=None
        )
        values = sampler.sample(["ram"])
        self.assertEqual(list(values), ["ram"])
        self.assertEqual(values["ram"], 45.6)

    def test_prime_seeds_cpu_and_returns_readings(self) -> None:
        sampler = sysmon.SystemSampler(
            psutil_module=FakePsutil(cpu=5.0, ram=20.0), nvml=None, windows_gpu=None
        )
        primed = sampler.prime(["cpu", "ram"])
        self.assertEqual(primed, {"cpu": 5.0, "ram": 20.0})

    def test_cpu_temp_falls_back_to_any_reported_sensor_group(self) -> None:
        psutil = FakePsutil(
            temps={"acpitz": [type("T", (), {"current": 43.2})()]}
        )
        sampler = sysmon.SystemSampler(
            psutil_module=psutil, nvml=None, windows_gpu=None
        )
        self.assertEqual(sampler.sample(["cpu_temp"])["cpu_temp"], 43.2)

    def test_non_list_metric_input_is_harmless(self) -> None:
        sampler = sysmon.SystemSampler(
            psutil_module=FakePsutil(), nvml=None, windows_gpu=None
        )
        self.assertEqual(sampler.sample(None), {})
        self.assertEqual(sysmon.format_line(None, {}), "")
        self.assertEqual(sysmon.format_line("cpu", {}), "")


class SysmonSettingsTests(unittest.TestCase):
    def test_roundtrip_cap_and_salvage(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "settings.json"
            original = settings_store.settings_file
            settings_store.settings_file = lambda: target
            try:
                Settings(perf_metrics=["ram", "gpu", "cpu"]).save()
                raw = json.loads(target.read_text(encoding="utf-8"))
                self.assertEqual(raw["schema_version"], 4)
                self.assertEqual(load_settings().perf_metrics, ["cpu", "gpu"])

                target.write_text(
                    json.dumps({"perf_metrics": ["cpu", "bogus", 5, "cpu"]}),
                    encoding="utf-8",
                )
                self.assertEqual(load_settings().perf_metrics, ["cpu"])

                target.write_text(json.dumps({"perf_metrics": "all"}), encoding="utf-8")
                self.assertEqual(load_settings().perf_metrics, [])

                target.write_text(
                    json.dumps(
                        {
                            "auto_backup": "yes",
                            "backup_dir": 7,
                            "backup_keep": 9999,
                            "last_backup": -5,
                        }
                    ),
                    encoding="utf-8",
                )
                salvaged = load_settings()
                self.assertFalse(salvaged.auto_backup)
                self.assertEqual(salvaged.backup_dir, "")
                self.assertEqual(salvaged.backup_keep, 5)
                self.assertIsNone(salvaged.last_backup)
            finally:
                settings_store.settings_file = original


class IndicatorUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        global _APP
        from PyQt6.QtWidgets import QApplication

        _APP = QApplication.instance() or QApplication([])

    def test_customize_dialog_limits_selection_to_two(self) -> None:
        from ui_engine import CustomizeDialog

        dialog = CustomizeDialog(None, "Lumen", {"perf_metrics": []})
        boxes = dialog.perf_boxes
        self.assertEqual(list(boxes), list(sysmon.METRIC_KEYS))
        boxes["cpu"].setChecked(True)
        boxes["ram"].setChecked(True)
        self.assertFalse(boxes["gpu"].isEnabled())
        self.assertFalse(boxes["gpu_temp"].isEnabled())
        self.assertEqual(dialog.values()["perf_metrics"], ["cpu", "ram"])
        boxes["cpu"].setChecked(False)
        self.assertTrue(boxes["gpu"].isEnabled())
        boxes["gpu"].setChecked(True)
        self.assertEqual(dialog.values()["perf_metrics"], ["gpu", "ram"])
        dialog.close()

    def test_customize_dialog_none_selected_keeps_plate_unchanged(self) -> None:
        from ui_engine import CustomizeDialog

        dialog = CustomizeDialog(None, "Lumen", {"perf_metrics": []})
        self.assertEqual(dialog.values()["perf_metrics"], [])
        self.assertTrue(all(box.isEnabled() for box in dialog.perf_boxes.values()))
        dialog.close()

    def test_backup_dialog_controls_update_the_settings_object(self) -> None:
        from ui_engine import BackupDialog

        settings = Settings()
        calls: list[int] = []
        dialog = BackupDialog(None, settings, on_apply=lambda: calls.append(1))
        self.assertFalse(dialog.auto_box.isChecked())
        dialog.auto_box.setChecked(True)
        self.assertTrue(settings.auto_backup)
        dialog.keep_box.setValue(9)
        self.assertEqual(settings.backup_keep, 9)
        self.assertEqual(len(calls), 2)
        self.assertIn("Last automatic backup: never", dialog.last_backup_label.text())
        self.assertIn("Backup folder:", dialog.location_label.text())
        dialog._use_default_folder()
        self.assertEqual(settings.backup_dir, "")
        self.assertEqual(len(calls), 3)
        dialog.close()


if __name__ == "__main__":
    unittest.main()
