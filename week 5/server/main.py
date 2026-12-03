"""Server FastAPI Lab-3 (Minggu 5): HTTP/REST, WebSocket Full-Duplex, & Auto-Flood Guard (C6)."""

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import os
import time
from typing import Dict, List, Literal, Optional
import uuid

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

FLOOD_THRESHOLD_HIGH = float(os.getenv("FLOOD_THRESHOLD_HIGH", "80.0"))
FLOOD_THRESHOLD_SAFE = float(os.getenv("FLOOD_THRESHOLD_SAFE", "70.0"))


class TelemetryIn(BaseModel):
    """Skema validasi Pydantic untuk ingest telemetri REST POST (201 vs 422)."""

    node_id: str = Field(..., min_length=3, max_length=64, examples=["ESP32_UNIB_01"])
    temp: float = Field(..., ge=-20.0, le=85.0, examples=[29.5])
    hum: float = Field(..., ge=0.0, le=100.0, examples=[74.2])
    water_level: float = Field(..., ge=0.0, le=150.0, examples=[42.5])
    soil_moisture: float = Field(default=50.0, ge=0.0, le=100.0, examples=[58.0])
    pump_state: Optional[Literal["ON", "OFF"]] = Field(default=None, examples=["OFF"])
    timestamp: Optional[int] = Field(default=None, ge=0, examples=[1796288983])


@dataclass
class GatewayState:
    start_time: float = field(default_factory=time.time)
    pump_state: Literal["ON", "OFF"] = "OFF"
    flood_guard_active: bool = False
    flood_guard_triggers: int = 0
    valid_201_count: int = 0
    rejected_422_count: int = 0
    ws_push_count: int = 0
    ws_ack_count: int = 0
    history: deque = field(default_factory=lambda: deque(maxlen=200))
    dashboards: List[WebSocket] = field(default_factory=list)
    devices: Dict[str, WebSocket] = field(default_factory=dict)


state = GatewayState()

app = FastAPI(
    title="IoT Lab-3 Gateway API — HTTP/REST & WebSocket Full-Duplex",
    description=(
        "Backend FastAPI Praktikum Minggu 5 Prodi S1 Informatika FT UNIB: "
        "REST POST (201/422), WebSocket Full-Duplex [WS-PUSH] + ACK, "
        "GET /api/v1/stats, dan proteksi Auto-Flood Guard (C6)."
    ),
    version="1.0.0",
)

if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_stats_payload() -> dict:
    """Bangun ringkasan statistik real-time untuk GET /api/v1/stats dan WebSocket."""
    items = list(state.history)
    if items:
        temps = [x["temp"] for x in items]
        hums = [x["hum"] for x in items]
        levels = [x["water_level"] for x in items]
        metrics = {
            "sample_count": len(items),
            "avg_temp": round(sum(temps) / len(temps), 2),
            "avg_hum": round(sum(hums) / len(hums), 2),
            "avg_water_level": round(sum(levels) / len(levels), 2),
            "max_water_level": round(max(levels), 2),
            "min_water_level": round(min(levels), 2),
            "latest_water_level": round(items[-1]["water_level"], 2),
        }
    else:
        metrics = {
            "sample_count": 0,
            "avg_temp": 0.0,
            "avg_hum": 0.0,
            "avg_water_level": 0.0,
            "max_water_level": 0.0,
            "min_water_level": 0.0,
            "latest_water_level": 0.0,
        }

    return {
        "total_requests": state.valid_201_count + state.rejected_422_count,
        "valid_201_count": state.valid_201_count,
        "rejected_422_count": state.rejected_422_count,
        "ws_push_count": state.ws_push_count,
        "ws_ack_count": state.ws_ack_count,
        "pump_state": state.pump_state,
        "flood_guard": {
            "active": state.flood_guard_active,
            "triggers": state.flood_guard_triggers,
            "threshold_high_cm": FLOOD_THRESHOLD_HIGH,
            "threshold_safe_cm": FLOOD_THRESHOLD_SAFE,
        },
        "connected_devices": list(state.devices.keys()),
        "connected_dashboards": len(state.dashboards),
        "metrics": metrics,
        "uptime_seconds": round(time.time() - state.start_time, 1),
    }


async def broadcast_dashboards(message: dict) -> None:
    """Kirim frame WebSocket Text ke seluruh Dashboard Web yang terhubung."""
    dead: List[WebSocket] = []
    text = json.dumps(message)
    for ws in list(state.dashboards):
        try:
            await ws.send_text(text)
        except Exception:
            dead.append(ws)
    for ws in dead:
        if ws in state.dashboards:
            state.dashboards.remove(ws)


async def push_command_to_devices(
    command: Literal["ON", "OFF"], source: str, reason: str = "MANUAL_CONTROL"
) -> dict:
    """Kirim perintah [WS-PUSH] seketika ke seluruh node ESP32/simulator terhubung."""
    cmd_id = str(uuid.uuid4())[:8]
    push_frame = {
        "type": "ws_push",
        "tag": "[WS-PUSH]",
        "cmd_id": cmd_id,
        "command": command,
        "source": source,
        "reason": reason,
        "timestamp": _utc_iso(),
    }

    delivered_to: List[str] = []
    dead_nodes: List[str] = []
    text = json.dumps(push_frame)

    for node_id, ws in list(state.devices.items()):
        try:
            await ws.send_text(text)
            delivered_to.append(node_id)
        except Exception:
            dead_nodes.append(node_id)

    for node_id in dead_nodes:
        state.devices.pop(node_id, None)

    state.ws_push_count += 1
    print(
        f"[WS-PUSH] cmd_id={cmd_id} command={command} source={source} "
        f"reason={reason} targets={delivered_to or 'NO_DEVICE_CONNECTED'}"
    )

    await broadcast_dashboards(
        {
            "type": "ws_push_log",
            "tag": "[WS-PUSH]",
            "cmd_id": cmd_id,
            "command": command,
            "source": source,
            "reason": reason,
            "delivered_to": delivered_to,
            "stats": build_stats_payload(),
            "timestamp": push_frame["timestamp"],
        }
    )
    return {"cmd_id": cmd_id, "delivered_to": delivered_to}


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Catat setiap kegagalan validasi Pydantic ke statistik sebelum mengembalikan 422."""
    state.rejected_422_count += 1
    print(f"[HTTP 422] Validasi Pydantic gagal pada {request.url.path}: {exc.errors()}")
    await broadcast_dashboards({"type": "stats_update", "stats": build_stats_payload()})
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors()},
    )


@app.get("/", include_in_schema=False)
async def serve_dashboard():
    """Sajikan antarmuka Dashboard Web interaktif."""
    index_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.isfile(index_path):
        return FileResponse(index_path)
    return {"message": "IoT Lab-3 Server aktif. Buka /docs untuk Swagger UI."}


@app.get("/health")
async def health_check():
    return {"status": "ok", "uptime_seconds": round(time.time() - state.start_time, 1)}


@app.post("/api/v1/telemetry", status_code=status.HTTP_201_CREATED)
async def ingest_telemetry(payload: TelemetryIn):
    """Ingest telemetri sensor via HTTP POST; kembalikan 201 (valid) atau 422 (invalid)."""
    state.valid_201_count += 1
    record = payload.model_dump()
    record["received_at"] = _utc_iso()
    if record["timestamp"] is None:
        record["timestamp"] = int(time.time())

    # Evaluasi C6: Auto-Flood Guard berbasis histeresis level air
    guard_event = None
    if record["water_level"] >= FLOOD_THRESHOLD_HIGH:
        was_active = state.flood_guard_active
        state.flood_guard_active = True
        if not was_active or state.pump_state == "ON":
            state.flood_guard_triggers += 1
            state.pump_state = "OFF"
            guard_event = (
                f"AUTO-FLOOD GUARD AKTIF: water_level={record['water_level']} cm "
                f">= {FLOOD_THRESHOLD_HIGH} cm. Pompa dipaksa OFF!"
            )
            print(f"[AUTO-FLOOD GUARD] {guard_event}")
            await push_command_to_devices(
                "OFF", source="AUTO_FLOOD_GUARD", reason="WATER_LEVEL_CRITICAL"
            )
    elif state.flood_guard_active and record["water_level"] < FLOOD_THRESHOLD_SAFE:
        state.flood_guard_active = False
        guard_event = (
            f"AUTO-FLOOD GUARD PULIH: water_level={record['water_level']} cm "
            f"< {FLOOD_THRESHOLD_SAFE} cm. Kendali manual dibuka."
        )
        print(f"[AUTO-FLOOD GUARD] {guard_event}")

    record["effective_pump_state"] = state.pump_state
    record["flood_guard_active"] = state.flood_guard_active
    state.history.append(record)

    await broadcast_dashboards(
        {
            "type": "telemetry",
            "data": record,
            "guard_event": guard_event,
            "stats": build_stats_payload(),
        }
    )

    return {
        "status": "created",
        "code": 201,
        "data": record,
        "guard_event": guard_event,
    }


@app.get("/api/v1/telemetry")
async def list_telemetry(limit: int = 20):
    """Ambil N rekaman telemetri terbaru."""
    clamped = max(1, min(limit, 200))
    return {"count": len(state.history), "items": list(state.history)[-clamped:]}


@app.get("/api/v1/stats")
async def get_stats():
    """Endpoint C6: Statistik telemetri, HTTP 201/422, WebSocket [WS-PUSH]+ACK, & Auto-Flood Guard."""
    return build_stats_payload()


@app.websocket("/ws/device/{node_id}")
async def device_websocket(websocket: WebSocket, node_id: str):
    """Kanal WebSocket Full-Duplex untuk ESP32 / simulator (menerima [WS-PUSH] & mengirim ACK)."""
    await websocket.accept()
    state.devices[node_id] = websocket
    print(f"[WS-DEVICE] Node terhubung (HTTP 101): {node_id}")

    await broadcast_dashboards(
        {
            "type": "device_status",
            "node_id": node_id,
            "status": "CONNECTED",
            "stats": build_stats_payload(),
            "timestamp": _utc_iso(),
        }
    )

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                msg = {"type": "raw", "message": raw}

            if msg.get("type") == "ack":
                state.ws_ack_count += 1
                ack_state = msg.get("pump_state", state.pump_state)
                if ack_state in ("ON", "OFF"):
                    state.pump_state = ack_state
                print(
                    f"[WS-ACK] node={node_id} cmd_id={msg.get('cmd_id')} "
                    f"pump_state={ack_state}"
                )
                await broadcast_dashboards(
                    {
                        "type": "ws_ack",
                        "node_id": node_id,
                        "cmd_id": msg.get("cmd_id"),
                        "pump_state": ack_state,
                        "source": msg.get("source", "DEVICE"),
                        "stats": build_stats_payload(),
                        "timestamp": _utc_iso(),
                    }
                )
    except WebSocketDisconnect:
        state.devices.pop(node_id, None)
        print(f"[WS-DEVICE] Node terputus: {node_id}")
        await broadcast_dashboards(
            {
                "type": "device_status",
                "node_id": node_id,
                "status": "DISCONNECTED",
                "stats": build_stats_payload(),
                "timestamp": _utc_iso(),
            }
        )


@app.websocket("/ws/dashboard")
async def dashboard_websocket(websocket: WebSocket):
    """Kanal WebSocket Full-Duplex untuk Dashboard Web (push telemetri & kontrol pompa instan)."""
    await websocket.accept()
    state.dashboards.append(websocket)
    print(f"[WS-DASHBOARD] Klien dashboard terhubung (HTTP 101). Total={len(state.dashboards)}")

    await websocket.send_text(
        json.dumps(
            {
                "type": "init",
                "stats": build_stats_payload(),
                "recent": list(state.history)[-10:],
                "timestamp": _utc_iso(),
            }
        )
    )

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue

            if msg.get("type") == "pump_control":
                desired = str(msg.get("command", "")).upper()
                if desired not in ("ON", "OFF"):
                    continue

                # Tolak perintah ON saat Auto-Flood Guard aktif
                if desired == "ON" and state.flood_guard_active:
                    await websocket.send_text(
                        json.dumps(
                            {
                                "type": "guard_blocked",
                                "message": (
                                    f"Perintah POMPA ON ditolak oleh Auto-Flood Guard "
                                    f"(level air >= {FLOOD_THRESHOLD_HIGH} cm)."
                                ),
                                "stats": build_stats_payload(),
                                "timestamp": _utc_iso(),
                            }
                        )
                    )
                    continue

                state.pump_state = desired
                await push_command_to_devices(
                    desired, source="DASHBOARD_WEB", reason="USER_BUTTON"
                )
    except WebSocketDisconnect:
        if websocket in state.dashboards:
            state.dashboards.remove(websocket)
        print(f"[WS-DASHBOARD] Klien dashboard terputus. Total={len(state.dashboards)}")
