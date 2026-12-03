"""Server CoAP Lab-5 (aiocoap): /.well-known/core, /sensor/temp (Observe), /actuator/siren (PUT), & /sensor/battery (C6)."""

import asyncio
import json
import logging
import math
import os
import time

import aiocoap
import aiocoap.resource as resource


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [COAP-SERVER] %(levelname)s %(message)s",
)
logger = logging.getLogger("coap-server")


class TempSensorResource(resource.ObservableResource):
    """Resource CoAP Observable untuk /sensor/temp (RFC 7641)."""

    def __init__(self) -> None:
        super().__init__()
        self.seq = 0
        self.temp_c = 28.5
        self.hum_pct = 74.0

    def get_link_description(self):
        return {
            "rt": "sensor.temp",
            "if": "sensor",
            "ct": "50",
            "obs": None,
        }

    def update_reading(self) -> None:
        self.seq += 1
        self.temp_c = round(28.0 + 2.5 * math.sin(self.seq * 0.4), 2)
        self.hum_pct = round(73.0 + 5.0 * math.cos(self.seq * 0.3), 1)
        self.updated_state()

    async def render_get(self, request):
        payload = json.dumps(
            {
                "node_id": "ESP32_UNIB_01",
                "seq": self.seq,
                "temp_c": self.temp_c,
                "hum_pct": self.hum_pct,
                "ts": int(time.time()),
            }
        ).encode("utf-8")
        return aiocoap.Message(code=aiocoap.CONTENT, payload=payload, content_format=50)


class SirenActuatorResource(resource.Resource):
    """Resource CoAP untuk /actuator/siren (GET & PUT ON/OFF)."""

    def __init__(self) -> None:
        super().__init__()
        self.state = "OFF"
        self.updated_at = int(time.time())

    def get_link_description(self):
        return {"rt": "actuator.siren", "if": "actuator", "ct": "50"}

    async def render_get(self, request):
        payload = json.dumps(
            {"actuator": "siren", "state": self.state, "updated_at": self.updated_at}
        ).encode("utf-8")
        return aiocoap.Message(code=aiocoap.CONTENT, payload=payload, content_format=50)

    async def render_put(self, request):
        raw = request.payload.decode("utf-8", errors="replace").strip()
        desired = None
        if raw.upper() in ("ON", "OFF"):
            desired = raw.upper()
        else:
            try:
                parsed = json.loads(raw)
                cand = str(parsed.get("state", "")).upper()
                if cand in ("ON", "OFF"):
                    desired = cand
            except json.JSONDecodeError:
                pass

        if desired is None:
            return aiocoap.Message(
                code=aiocoap.BAD_REQUEST,
                payload=b'{"error":"Gunakan payload ON, OFF, atau {\\"state\\":\\"ON\\"}"}',
            )

        self.state = desired
        self.updated_at = int(time.time())
        logger.info("PUT /actuator/siren -> state=%s", self.state)
        resp_payload = json.dumps(
            {"actuator": "siren", "state": self.state, "updated_at": self.updated_at}
        ).encode("utf-8")
        return aiocoap.Message(code=aiocoap.CHANGED, payload=resp_payload, content_format=50)


class BatteryResource(resource.ObservableResource):
    """Modifikasi C6: Resource /sensor/battery terdaftar di /.well-known/core."""

    def __init__(self) -> None:
        super().__init__()
        self.voltage_v = 4.08
        self.percentage = 86.0

    def get_link_description(self):
        return {
            "rt": "sensor.battery",
            "if": "sensor",
            "ct": "50",
            "obs": None,
        }

    def step_drain(self, tick: int) -> None:
        # Simulasi dinamika tegangan baterai 3.6V - 4.2V
        self.percentage = round(88.0 - (tick % 20) * 0.5, 1)
        self.voltage_v = round(3.6 + (self.percentage / 100.0) * 0.6, 3)
        self.updated_state()

    async def render_get(self, request):
        status_str = "LOW" if self.percentage < 25.0 else "NORMAL"
        payload = json.dumps(
            {
                "node_id": "ESP32_UNIB_01",
                "battery_v": self.voltage_v,
                "battery_pct": self.percentage,
                "status": status_str,
                "ts": int(time.time()),
            }
        ).encode("utf-8")
        return aiocoap.Message(code=aiocoap.CONTENT, payload=payload, content_format=50)


async def periodic_sensor_loop(
    temp_res: TempSensorResource, battery_res: BatteryResource, interval_s: float
) -> None:
    tick = 0
    while True:
        await asyncio.sleep(interval_s)
        tick += 1
        temp_res.update_reading()
        battery_res.step_drain(tick)


async def main() -> None:
    host = os.getenv("COAP_HOST", "0.0.0.0")
    port = int(os.getenv("COAP_PORT", "5683"))
    interval_s = float(os.getenv("OBSERVE_INTERVAL_S", "2.0"))

    root = resource.Site()
    root.add_resource(
        (".well-known", "core"),
        resource.WKCResource(root.get_resources_as_linkheader),
    )

    temp_res = TempSensorResource()
    siren_res = SirenActuatorResource()
    battery_res = BatteryResource()

    root.add_resource(("sensor", "temp"), temp_res)
    root.add_resource(("actuator", "siren"), siren_res)
    root.add_resource(("sensor", "battery"), battery_res)

    await aiocoap.Context.create_server_context(root, bind=(host, port))
    logger.info("CoAP server aktif di coap://%s:%d", host, port)
    logger.info("Resource terdaftar: /.well-known/core, /sensor/temp, /actuator/siren, /sensor/battery")

    await periodic_sensor_loop(temp_res, battery_res, interval_s)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("CoAP server dihentikan.")
