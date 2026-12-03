"""Unit test statistik P50/P95 RTT, Delivery Ratio (C3), & discovery CoRE Link C6."""

import os
import sys
import unittest

sys.path.insert(
    0,
    os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "benchmark_runner")
    ),
)

from stats_utils import parse_core_link_paths, percentile, summarize_measurements


class TestWeek7CoapAndStats(unittest.TestCase):
    def test_core_link_includes_battery_resource_c6(self):
        sample_wkc = (
            '</.well-known/core>,</sensor/temp>;rt="sensor.temp";if="sensor";ct="50";obs,'
            '</actuator/siren>;rt="actuator.siren";if="actuator";ct="50",'
            '</sensor/battery>;rt="sensor.battery";if="sensor";ct="50";obs'
        )
        paths = parse_core_link_paths(sample_wkc)
        self.assertIn("/sensor/temp", paths)
        self.assertIn("/actuator/siren", paths)
        self.assertIn("/sensor/battery", paths)

    def test_p50_p95_and_delivery_ratio(self):
        rtts = [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0]
        self.assertAlmostEqual(percentile(rtts, 50.0), 55.0)
        self.assertAlmostEqual(percentile(rtts, 95.0), 95.5)

        summary = summarize_measurements([12.0, None, 18.0, 24.0, None], total_sent=5)
        self.assertEqual(summary["sent"], 5)
        self.assertEqual(summary["delivered"], 3)
        self.assertAlmostEqual(summary["delivery_ratio_pct"], 60.0)
        self.assertAlmostEqual(summary["p50_rtt_ms"], 18.0)


if __name__ == "__main__":
    unittest.main()
