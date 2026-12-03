"""Simulator Perangkat ESP32 (HTTP POST Telemetry + WebSocket Full-Duplex [WS-PUSH] & ACK)."""

import argparse
import asyncio
import json
import math
import random
import time

import httpx
import websockets


async def telemetry_loop(
    client: httpx.AsyncClient,
    base_http_url: str,
    node_id: str,
    interval: float,
    state_ref: dict,
    flood_after: int,
    test_422: bool,
) -> None:
    seq = 0
    sent_422 = False
    while True:
        seq += 1
        phase = seq * 0.35
        water_level = round(42.0 + 18.0 * math.sin(phase) + random.uniform(-1.5, 1.5), 2)
        if flood_after > 0 and seq >= flood_after and seq < flood_after + 4:
            # Simulasi lonjakan banjir untuk memicu Auto-Flood Guard (>= 80 cm)
            water_level = 88.5

        payload = {
            "node_id": node_id,
            "temp": round(28.0 + 3.0 * math.cos(phase), 2),
            "hum": round(72.0 + 8.0 * math.sin(phase), 1),
            "water_level": water_level,
            "soil_moisture": round(55.0 + 10.0 * math.sin(phase), 1),
            "pump_state": state_ref["pump_state"],
            "timestamp": int(time.time()),
        }

        try:
            resp = await client.post(f"{base_http_url}/api/v1/telemetry", json=payload)
            print(
                f"[HTTP POST] seq={seq} status={resp.status_code} "
                f"water={water_level}cm pump={state_ref['pump_state']}"
            )
            if test_422 and not sent_422 and seq == 2:
                sent_422 = True
                bad_payload = {"node_id": "X", "temp": 999.0, "hum": -10, "water_level": 500}
                bad_resp = await client.post(f"{base_http_url}/api/v1/telemetry", json=bad_payload)
                print(f"[HTTP POST INVALID] Uji validasi Pydantic -> status={bad_resp.status_code}")
        except Exception as exc:
            print(f"[HTTP ERROR] Gagal mengirim POST telemetri: {exc}")

        await asyncio.sleep(interval)


async def websocket_loop(ws_url: str, node_id: str, state_ref: dict) -> None:
    while True:
        try:
            async with websockets.connect(ws_url) as ws:
                print(f"[WS-CLIENT] Terhubung ke {ws_url} (HTTP 101 Switching Protocols)")
                async for raw in ws:
                    msg = json.loads(raw)
                    if msg.get("type") == "ws_push":
                        cmd = msg.get("command", "OFF")
                        cmd_id = msg.get("cmd_id")
                        reason = msg.get("reason")
                        state_ref["pump_state"] = cmd
                        print(
                            f"[WS-PUSH DITERIMA] cmd_id={cmd_id} command={cmd} "
                            f"reason={reason} -> Pompa sekarang {cmd}"
                        )
                        ack = {
                            "type": "ack",
                            "cmd_id": cmd_id,
                            "node_id": node_id,
                            "pump_state": cmd,
                            "source": f"SIMULATOR_{node_id}",
                            "timestamp": int(time.time()),
                        }
                        await ws.send(json.dumps(ack))
                        print(f"[WS-ACK DIKIRIM] cmd_id={cmd_id} pump_state={cmd}")
        except Exception as exc:
            print(f"[WS-CLIENT] Koneksi terputus ({exc}). Reconnect dalam 2 detik...")
            await asyncio.sleep(2.0)


async def run_simulator(args: argparse.Namespace) -> None:
    base_http = f"http://{args.host}:{args.port}"
    ws_url = f"ws://{args.host}:{args.port}/ws/device/{args.node_id}"
    state_ref = {"pump_state": "OFF"}

    async with httpx.AsyncClient(timeout=5.0) as client:
        await asyncio.gather(
            telemetry_loop(
                client,
                base_http,
                args.node_id,
                args.interval,
                state_ref,
                args.flood_after,
                args.test_422,
            ),
            websocket_loop(ws_url, args.node_id, state_ref),
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Simulator Perangkat ESP32 (HTTP POST + WebSocket [WS-PUSH] & ACK)"
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host server FastAPI.")
    parser.add_argument("--port", type=int, default=8000, help="Port server FastAPI.")
    parser.add_argument("--node-id", default="ESP32_UNIB_01", help="ID node perangkat.")
    parser.add_argument("--interval", type=float, default=2.0, help="Interval HTTP POST (detik).")
    parser.add_argument(
        "--flood-after",
        type=int,
        default=0,
        help="Picu lonjakan level air >= 80 cm setelah paket ke-N (uji Auto-Flood Guard).",
    )
    parser.add_argument(
        "--test-422",
        action="store_true",
        help="Kirim 1 paket invalid pada siklus ke-2 untuk menguji HTTP 422.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    try:
        asyncio.run(run_simulator(parse_args()))
    except KeyboardInterrupt:
        print("\n[SIMULATOR] Dihentikan oleh pengguna.")
