"""Benchmark empiris serialisasi JSON vs CBOR (RFC 8949) vs Protocol Buffers v3."""

import json
import sys
import time

import cbor2

try:
    import telemetry_pb2
except ImportError:
    print(
        "[ERROR] Modul 'telemetry_pb2' belum ditemukan.\n"
        "Kompilasi skema Protobuf terlebih dahulu:\n"
        "    protoc --python_out=. telemetry.proto",
        file=sys.stderr,
    )
    sys.exit(1)


def main() -> None:
    data = {
        "node_id": "ESP32_UNIB_01",
        "timestamp": 1794212500,
        "seq": 1024,
        "temp": 29.85,
        "hum": 78.4,
        "lux": 650,
        "battery": 3.95,
        "status": "ONLINE",
    }
    iterations = 10_000

    t0 = time.perf_counter()
    for _ in range(iterations):
        jb = json.dumps(data).encode("utf-8")
    t_json = (time.perf_counter() - t0) / iterations * 1e6

    t0 = time.perf_counter()
    for _ in range(iterations):
        cb = cbor2.dumps(data)
    t_cbor = (time.perf_counter() - t0) / iterations * 1e6

    pkt = telemetry_pb2.TelemetryPacket(**data)
    t0 = time.perf_counter()
    for _ in range(iterations):
        pb = pkt.SerializeToString()
    t_proto = (time.perf_counter() - t0) / iterations * 1e6

    red_cbor = (1.0 - len(cb) / len(jb)) * 100.0
    red_proto = (1.0 - len(pb) / len(jb)) * 100.0

    print(
        f"JSON={len(jb)}B ({t_json:.2f}us) | "
        f"CBOR={len(cb)}B ({t_cbor:.2f}us) | "
        f"Proto={len(pb)}B ({t_proto:.2f}us)"
    )
    print("\nRingkasan Tabel 3.1 (N = 10.000 Iterasi):")
    print(f"- JSON (RFC 8259)    : {len(jb):>3} Byte | {t_json:>7.2f} us | Reduksi:  0.00% (Baseline)")
    print(f"- CBOR (RFC 8949)    : {len(cb):>3} Byte | {t_cbor:>7.2f} us | Reduksi: {red_cbor:>5.2f}%")
    print(f"- Protocol Buffers v3: {len(pb):>3} Byte | {t_proto:>7.2f} us | Reduksi: {red_proto:>5.2f}%")


if __name__ == "__main__":
    main()
