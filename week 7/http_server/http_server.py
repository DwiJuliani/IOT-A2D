"""Server HTTP/REST Pembanding untuk Benchmarking Protokol Lab-5."""

import time
from fastapi import FastAPI, status
from pydantic import BaseModel

app = FastAPI(title="Lab-5 HTTP Benchmark Target", version="1.0.0")


class HttpTelemetry(BaseModel):
    node_id: str
    seq: int
    temp_c: float


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/sensor/temp")
async def get_temp():
    return {"node_id": "ESP32_UNIB_01", "temp_c": 28.5, "ts": int(time.time())}


@app.post("/telemetry", status_code=status.HTTP_201_CREATED)
async def post_telemetry(payload: HttpTelemetry):
    return {"status": "created", "seq": payload.seq, "ts": int(time.time())}
