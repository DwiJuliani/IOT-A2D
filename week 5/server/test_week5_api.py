"""Pengujian otomatis endpoint REST (201/422), GET /api/v1/stats, [WS-PUSH]+ACK, & Auto-Flood Guard."""

import json
import unittest

try:
    from fastapi.testclient import TestClient
    from main import app, state

    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False


@unittest.skipUnless(FASTAPI_AVAILABLE, "FastAPI/httpx belum terpasang di lingkungan Python ini.")
class TestWeek5Gateway(unittest.TestCase):
    def setUp(self):
        state.pump_state = "OFF"
        state.flood_guard_active = False
        state.flood_guard_triggers = 0
        state.valid_201_count = 0
        state.rejected_422_count = 0
        state.ws_push_count = 0
        state.ws_ack_count = 0
        state.history.clear()
        state.dashboards.clear()
        state.devices.clear()
        self.client = TestClient(app)

    def test_post_telemetry_201_and_422_and_stats(self):
        valid_payload = {
            "node_id": "ESP32_UNIB_01",
            "temp": 29.5,
            "hum": 75.0,
            "water_level": 45.0,
            "soil_moisture": 60.0,
        }
        r_ok = self.client.post("/api/v1/telemetry", json=valid_payload)
        self.assertEqual(r_ok.status_code, 201)

        invalid_payload = {
            "node_id": "X",  # terlalu pendek (< 3)
            "temp": 999.0,   # di luar batas (-20..85)
            "hum": -5.0,     # di luar batas (0..100)
            "water_level": 40.0,
        }
        r_bad = self.client.post("/api/v1/telemetry", json=invalid_payload)
        self.assertEqual(r_bad.status_code, 422)

        stats = self.client.get("/api/v1/stats").json()
        self.assertEqual(stats["valid_201_count"], 1)
        self.assertEqual(stats["rejected_422_count"], 1)
        self.assertEqual(stats["total_requests"], 2)

    def test_websocket_push_and_ack_plus_auto_flood_guard(self):
        with self.client.websocket_connect("/ws/device/ESP32_UNIB_01") as ws_dev:
            with self.client.websocket_connect("/ws/dashboard") as ws_dash:
                init_msg = json.loads(ws_dash.receive_text())
                self.assertEqual(init_msg["type"], "init")

                # 1) Dashboard mengirim kontrol pompa ON -> Server [WS-PUSH] ke device
                ws_dash.send_text(json.dumps({"type": "pump_control", "command": "ON"}))
                push_to_dev = json.loads(ws_dev.receive_text())
                self.assertEqual(push_to_dev["tag"], "[WS-PUSH]")
                self.assertEqual(push_to_dev["command"], "ON")

                # Dashboard menerima log [WS-PUSH]
                dash_push_log = json.loads(ws_dash.receive_text())
                self.assertEqual(dash_push_log["type"], "ws_push_log")

                # Device membalas ACK -> Dashboard langsung menerima ACK
                ws_dev.send_text(
                    json.dumps(
                        {
                            "type": "ack",
                            "cmd_id": push_to_dev["cmd_id"],
                            "pump_state": "ON",
                            "source": "ESP32_UNIB_01",
                        }
                    )
                )
                dash_ack = json.loads(ws_dash.receive_text())
                self.assertEqual(dash_ack["type"], "ws_ack")
                self.assertEqual(dash_ack["pump_state"], "ON")

                # 2) Simulasi lonjakan level air >= 80 cm -> Auto-Flood Guard memaksa OFF
                r_flood = self.client.post(
                    "/api/v1/telemetry",
                    json={
                        "node_id": "ESP32_UNIB_01",
                        "temp": 28.0,
                        "hum": 88.0,
                        "water_level": 86.0,
                        "soil_moisture": 95.0,
                    },
                )
                self.assertEqual(r_flood.status_code, 201)
                push_flood = json.loads(ws_dev.receive_text())
                self.assertEqual(push_flood["command"], "OFF")
                self.assertEqual(push_flood["source"], "AUTO_FLOOD_GUARD")

                stats = self.client.get("/api/v1/stats").json()
                self.assertTrue(stats["flood_guard"]["active"])
                self.assertGreaterEqual(stats["flood_guard"]["triggers"], 1)
                self.assertEqual(stats["pump_state"], "OFF")


if __name__ == "__main__":
    unittest.main()
