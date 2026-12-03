"""Simulator pengirim data serial UART ESP32 (Mode PTY Linux/macOS & TCP Loopback)."""

import argparse
import json
import math
import os
import random
import signal
import socket
import sys
import time


RUNNING = True


def _handle_signal(signum, frame):
    global RUNNING
    RUNNING = False


def build_telemetry_payload(node_id: str, seq: int) -> dict:
    """Bangun payload JSON identik format ESP32 DevKitC (Section 2.2 & Listing 2)."""
    phase = seq * 0.25
    raw_adc = int(2048 + 1200 * math.sin(phase) + random.randint(-25, 25))
    raw_adc = max(0, min(4095, raw_adc))
    voltage = (raw_adc / 4095.0) * 3.3

    return {
        "node_id": node_id,
        "timestamp": int(time.time()),
        "seq": seq,
        "temp": round(25.0 + voltage * 4.0, 2),
        "hum": round(60.0 + ((4095 - raw_adc) / 4095.0) * 30.0, 1),
        "lux": int(raw_adc / 4),
        "battery": round(3.6 + (voltage / 3.3) * 0.6, 2),
        "status": "ONLINE",
    }


def run_pty_mode(node_id: str, interval: float, inject_corrupt_first: bool) -> None:
    """Jalankan simulator via pseudo-terminal (pty) pada Linux/macOS."""
    import pty

    master_fd, slave_fd = pty.openpty()
    slave_name = os.ttyname(slave_fd)
    print(f"[SIMULATOR-PTY] Port serial virtual aktif di: {slave_name}")
    print(f"[SIMULATOR-PTY] Jalankan gateway: python3 gateway_service.py --port {slave_name}")

    seq = 0
    try:
        if inject_corrupt_first:
            # Simulasi potongan frame awal sebelum sync newline (diuji oleh JSONDecodeError handler)
            os.write(master_fd, b'{"node_id":"ESP32_UNIB_PARTIAL\n')

        while RUNNING:
            seq += 1
            payload = build_telemetry_payload(node_id, seq)
            frame = (json.dumps(payload) + "\r\n").encode("utf-8")
            os.write(master_fd, frame)
            print(f"[SIMULATOR-PTY] TX seq={seq}: {frame.decode().strip()}")
            time.sleep(interval)
    finally:
        os.close(master_fd)
        os.close(slave_fd)
        print("[SIMULATOR-PTY] Port virtual ditutup.")


def run_tcp_mode(
    host: str, port: int, node_id: str, interval: float, inject_corrupt_first: bool
) -> None:
    """Jalankan simulator via TCP socket (kompatibel pyserial socket://host:port di Windows/Docker)."""
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((host, port))
    server.listen(1)
    server.settimeout(1.0)

    print(f"[SIMULATOR-TCP] Mendengarkan di {host}:{port}")
    print(f"[SIMULATOR-TCP] URL pyserial lokal : socket://127.0.0.1:{port}")
    print(f"[SIMULATOR-TCP] URL pyserial Docker: socket://host.docker.internal:{port}")

    seq = 0
    try:
        while RUNNING:
            try:
                conn, addr = server.accept()
            except socket.timeout:
                continue

            print(f"[SIMULATOR-TCP] Gateway terhubung dari {addr}")
            conn.settimeout(1.0)
            try:
                if inject_corrupt_first:
                    conn.sendall(b'{"node_id":"ESP32_PARTIAL_FRAGMENT\n')
                    inject_corrupt_first = False

                while RUNNING:
                    seq += 1
                    payload = build_telemetry_payload(node_id, seq)
                    frame = (json.dumps(payload) + "\r\n").encode("utf-8")
                    conn.sendall(frame)
                    print(f"[SIMULATOR-TCP] TX seq={seq}: {frame.decode().strip()}")

                    slept = 0.0
                    while RUNNING and slept < interval:
                        step = min(0.2, interval - slept)
                        time.sleep(step)
                        slept += step
            except (BrokenPipeError, ConnectionResetError, OSError) as exc:
                print(f"[SIMULATOR-TCP] Koneksi klien terputus ({exc}). Menunggu koneksi ulang...")
            finally:
                conn.close()
    finally:
        server.close()
        print("[SIMULATOR-TCP] Server dihentikan.")


def parse_args() -> argparse.Namespace:
    default_mode = "tcp" if os.name == "nt" else "pty"
    parser = argparse.ArgumentParser(
        description="Simulator aliran serial JSON ESP32 untuk Praktikum IoT Minggu 4"
    )
    parser.add_argument(
        "--mode",
        choices=["pty", "tcp"],
        default=default_mode,
        help="Mode port virtual: 'pty' (Linux/macOS) atau 'tcp' (Windows/Docker).",
    )
    parser.add_argument("--host", default="0.0.0.0", help="Host bind untuk mode TCP.")
    parser.add_argument("--port", type=int, default=9000, help="Port bind untuk mode TCP.")
    parser.add_argument("--node-id", default="ESP32_UNIB_01", help="ID node sensor.")
    parser.add_argument("--interval", type=float, default=2.0, help="Interval kirim (detik).")
    parser.add_argument(
        "--corrupt-first",
        action="store_true",
        help="Kirim potongan JSON rusak di awal untuk menguji penanganan JSONDecodeError.",
    )
    return parser.parse_args()


def main() -> None:
    signal.signal(signal.SIGINT, _handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_signal)

    args = parse_args()
    if args.mode == "pty":
        if os.name == "nt":
            print(
                "[SIMULATOR] Modul 'pty' tidak tersedia di Windows. "
                "Beralih ke mode 'tcp' secara otomatis.",
                file=sys.stderr,
            )
            run_tcp_mode(args.host, args.port, args.node_id, args.interval, args.corrupt_first)
        else:
            run_pty_mode(args.node_id, args.interval, args.corrupt_first)
    else:
        run_tcp_mode(args.host, args.port, args.node_id, args.interval, args.corrupt_first)


if __name__ == "__main__":
    main()
