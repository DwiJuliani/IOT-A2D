"""Eksperimen 3: Simulasi Crash Client untuk Menguji LWT (RETAINED 'offline' pada ~1.5 x T_KA)."""

import argparse
import os
import time

try:
    import paho.mqtt.client as mqtt
except ImportError:
    mqtt = None


def make_client(client_id: str):
    if mqtt is None:
        raise RuntimeError("Pustaka 'paho-mqtt' belum terpasang. Jalankan: pip install -r requirements.txt")
    if hasattr(mqtt, "CallbackAPIVersion"):
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
    return mqtt.Client(client_id=client_id)


def expected_lwt_timeout(keepalive_s: int) -> float:
    """Spesifikasi MQTT: broker memicu LWT jika tidak ada paket dalam ~1.5 * T_KA."""
    return 1.5 * float(keepalive_s)


def run_watcher(host: str, port: int, topic: str) -> None:
    """Pantau topik status LWT dan cetak stempel waktu kedatangan payload RETAINED."""
    watcher = make_client("lab4_lwt_watcher")

    def on_message(client, userdata, msg):
        ts = time.strftime("%H:%M:%S")
        print(
            f"[WATCHER {ts}] topic={msg.topic} | payload={msg.payload.decode()!r} "
            f"| qos={msg.qos} | retain={bool(msg.retain)}"
        )

    watcher.on_message = on_message
    watcher.connect(host, port, keepalive=30)
    watcher.subscribe(topic, qos=1)
    print(f"[WATCHER] Memantau LWT di {topic} (tekan Ctrl+C untuk berhenti)...")
    try:
        watcher.loop_forever()
    except KeyboardInterrupt:
        watcher.disconnect()


def run_publisher_with_crash(
    host: str,
    port: int,
    client_id: str,
    status_topic: str,
    telemetry_topic: str,
    keepalive: int,
    crash_after: float,
) -> None:
    """Hubungkan node dengan LWT 'offline' RETAINED, lalu crash mendadak tanpa DISCONNECT."""
    client = make_client(client_id)

    # Konfigurasi Last Will & Testament sebelum connect()
    client.will_set(status_topic, payload="offline", qos=1, retain=True)
    client.connect(host, port, keepalive=keepalive)
    client.loop_start()

    # Publikasikan status awal 'online' (retained)
    info = client.publish(status_topic, payload="online", qos=1, retain=True)
    info.wait_for_publish()
    start_ts = time.perf_counter()
    print(
        f"[LWT-NODE] Terhubung (T_KA={keepalive}s, estimasi LWT ~{expected_lwt_timeout(keepalive):.1f}s). "
        f"Status awal 'online' (RETAINED) dikirim ke {status_topic}."
    )

    seq = 0
    while True:
        elapsed = time.perf_counter() - start_ts
        if crash_after > 0 and elapsed >= crash_after:
            crash_clock = time.strftime("%H:%M:%S")
            print(
                f"\n[CRASH @ {crash_clock}] --crash-after={crash_after}s tercapai! "
                f"Memutus soket TCP paksa TANPA paket MQTT DISCONNECT..."
            )
            print(
                f"[INFO] Pantau MQTT Explorer / --watch: LWT 'offline' (RETAINED) "
                f"akan muncul ~{expected_lwt_timeout(keepalive):.1f} detik dari sekarang."
            )
            sock = client.socket()
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
            # Keluar seketika agar paho-mqtt tidak mengirim DISCONNECT atau memulihkan koneksi
            os._exit(0)

        seq += 1
        client.publish(telemetry_topic, payload=f'{{"node":"{client_id}","seq":{seq}}}', qos=0)
        print(f"[TELEMETRY] seq={seq} (elapsed={elapsed:.1f}s)")
        time.sleep(2.0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Simulasi Crash Node MQTT untuk Menguji LWT RETAINED (~1.5 x T_KA)"
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host broker Mosquitto.")
    parser.add_argument("--port", type=int, default=1883, help="Port broker Mosquitto.")
    parser.add_argument("--client-id", default="esp32_irigasi_01", help="Client ID node.")
    parser.add_argument(
        "--status-topic",
        default="unib/iot/irigasi/esp32_01/status",
        help="Topik LWT status online/offline.",
    )
    parser.add_argument(
        "--telemetry-topic",
        default="unib/iot/irigasi/esp32_01/telemetry",
        help="Topik telemetri periodik.",
    )
    parser.add_argument(
        "--keepalive",
        type=int,
        default=10,
        help="Nilai Keep-Alive T_KA dalam detik (default: 10s -> LWT ~15s).",
    )
    parser.add_argument(
        "--crash-after",
        "-crash-after",
        type=float,
        default=6.0,
        help="Detik sebelum soket diputus paksa tanpa DISCONNECT.",
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Jalankan sebagai pemantau topik LWT untuk mencatat timestamp kedatangan.",
    )
    args = parser.parse_args()

    if args.watch:
        run_watcher(args.host, args.port, args.status_topic)
    else:
        run_publisher_with_crash(
            args.host,
            args.port,
            args.client_id,
            args.status_topic,
            args.telemetry_topic,
            args.keepalive,
            args.crash_after,
        )
