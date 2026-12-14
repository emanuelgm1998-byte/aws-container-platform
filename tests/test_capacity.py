import unittest

from container_platform.capacity import summarize
from container_platform.common import ROOT
from container_platform.configuration import load


class CapacityTests(unittest.TestCase):
    def test_sample_fixed_service(self):
        config = load(ROOT / "config/platform.example.yaml")
        report = summarize(config["services"])
        for total in report["totals"].values():
            self.assertEqual(total, {"tasks": 1, "cpu_units": 256, "memory_mib": 512})

    def test_mixed_services(self):
        api = {"name": "api", "desired": 3, "cpu": 512, "memory": 1024, "scaling": {"minimum": 2, "maximum": 5}}
        worker = {"name": "worker", "desired": 1, "cpu": 256, "memory": 512, "scaling": None}
        report = summarize([api, worker])
        self.assertEqual(report["services"]["api"]["minimum"]["tasks"], 2)
        self.assertEqual(report["totals"]["minimum"]["tasks"], 3)
        self.assertEqual(report["totals"]["desired"]["cpu_units"], 1792)
        self.assertEqual(report["totals"]["maximum"]["memory_mib"], 5632)
