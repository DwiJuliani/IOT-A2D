"""Unit test logika topik wildcard (+/#), estimasi LWT 1.5*T_KA, & fungsi pendukung Week 6."""

import unittest

from topic_wildcard_demo import match_topic_filter
from lwt_crash_simulator import expected_lwt_timeout


class TestWeek6MqttLogic(unittest.TestCase):
    def test_single_level_wildcard_plus(self):
        flt = "unib/iot/irigasi/+/suhu"
        self.assertTrue(match_topic_filter(flt, "unib/iot/irigasi/zona1/suhu"))
        self.assertTrue(match_topic_filter(flt, "unib/iot/irigasi/zona2/suhu"))
        self.assertFalse(match_topic_filter(flt, "unib/iot/irigasi/zona1/kelembaban"))
        self.assertFalse(match_topic_filter(flt, "unib/iot/irigasi/zona1/detail/suhu"))

    def test_multi_level_wildcard_hash(self):
        flt = "unib/iot/irigasi/#"
        self.assertTrue(match_topic_filter(flt, "unib/iot/irigasi/zona1/suhu"))
        self.assertTrue(match_topic_filter(flt, "unib/iot/irigasi/zona2/pompa/status"))
        self.assertFalse(match_topic_filter(flt, "unib/iot/smartlamp/status"))
        self.assertFalse(match_topic_filter("#", "$SYS/broker/uptime"))

    def test_lwt_timeout_calculation(self):
        self.assertAlmostEqual(expected_lwt_timeout(10), 15.0)
        self.assertAlmostEqual(expected_lwt_timeout(20), 30.0)


if __name__ == "__main__":
    unittest.main()
