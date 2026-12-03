"""Eksperimen 2: Log Transaksi QoS 0/1/2 & Pembuktian Persistent Session (Tabel 3.1-3.2)."""

import argparse
import json
import time

import paho.mqtt.client as mqtt


def make_client(client_id: str, clean_session: bool = True) -> mqtt.Client:
    if hasattr(mqtt, "CallbackAPIVersion"):
        return mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=client_id,
            clean_session=clean_session,
        )
    return mqtt.Client(client_id=client_id, clean_session=clean_session)


def run_qos_benchmark(host: str, port: int, count: int) -> None:
    """Uji perbandingan latensi & handshake QoS 0, QoS 1 (PUBACK), dan QoS 2 (4-way)."""
    topic_base = "unib/iot/irigasi/qos_test"
    pub = make_client("lab4_qos_pub", clean_session=True)
    sub = make_client("lab4_qos_sub", clean_session=True)

    received_counts = {0: 0, 1: 0, 2: 0}

    def on_message(client, userdata, msg):
        received_counts[msg.qos] = received_counts.get(msg.qos, 0) + 1
        print(f"  [SUB RX] qos={msg.qos} mid={msg.mid} topic={msg.topic} payload={msg.payload.decode()}")

    sub.on_message = on_message
    sub.connect(host, port, keepalive=30)
    sub.subscribe(f"{topic_base}/#", qos=2)
    sub.loop_start()
    time.sleep(0.4)

    pub.connect(host, port, keepalive=30)
    pub.loop_start()
    time.sleep(0.3)

    print("=== Uji Transaksi QoS 0 / QoS 1 / QoS 2 ===")
    for qos_level in (0, 1, 2):
        t0 = time.perf_counter()
        for seq in range(1, count + 1):
            payload = json.dumps({"qos": qos_level, "seq": seq, "ts": round(time.time(), 3)})
            info = pub.publish(f"{topic_base}/q{qos_level}", payload=payload, qos=qos_level)
            info.wait_for_publish()
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        avg_ms = elapsed_ms / count
        print(
            f"[QoS {qos_level}] {count} pesan selesai dipublikasikan: "
            f"total={elapsed_ms:.2f} ms (rata-rata={avg_ms:.2f} ms/pesan)"
        )
        time.sleep(0.3)

    time.sleep(0.5)
    print(f"[RINGKASAN RX] Diterima subscriber: {received_counts}")

    pub.loop_stop()
    sub.loop_stop()
    pub.disconnect()
    sub.disconnect()


def run_persistent_session_demo(host: str, port: int, client_id: str) -> None:
    """Buktikan bahwa pesan QoS 1/2 disimpan broker saat klien clean_session=False offline."""
    topic = "unib/iot/irigasi/persistent/cmd"
    missed_messages = []

    def on_message(client, userdata, msg):
        text = msg.payload.decode()
        missed_messages.append((msg.qos, text))
        print(f"[PERSISTENT RX] qos={msg.qos} topic={msg.topic} payload={text}")

    print("\n=== Langkah 1: Subscriber terhubung dengan clean_session=False & subscribe QoS 1 ===")
    sub1 = make_client(client_id, clean_session=False)
    sub1.on_message = on_message
    sub1.connect(host, port, keepalive=30)
    sub1.subscribe(topic, qos=1)
    sub1.loop_start()
    time.sleep(0.6)

    print("=== Langkah 2: Subscriber disconnect sementara (simulasi jaringan mati) ===")
    sub1.loop_stop()
    sub1.disconnect()
    time.sleep(0.6)

    print("=== Langkah 3: Publisher mengirim 3 perintah QoS 1 saat subscriber OFFLINE ===")
    pub = make_client("lab4_persistent_pub", clean_session=True)
    pub.connect(host, port, keepalive=30)
    pub.loop_start()
    for i in range(1, 4):
        payload = json.dumps({"cmd": "IRIGASI_ZONA_1", "seq": i, "sent_while": "OFFLINE"})
        info = pub.publish(topic, payload=payload, qos=1)
        info.wait_for_publish()
        print(f"[PUB OFFLINE-QUEUE] Terkirim ke broker (QoS 1): {payload}")
        time.sleep(0.2)
    pub.loop_stop()
    pub.disconnect()

    print("=== Langkah 4: Subscriber reconnect dengan client_id yang sama (clean_session=False) ===")
    sub2 = make_client(client_id, clean_session=False)
    sub2.on_message = on_message
    sub2.connect(host, port, keepalive=30)
    sub2.loop_start()
    time.sleep(1.5)
    sub2.loop_stop()
    sub2.disconnect()

    print(
        f"\n[HASIL PERSISTENT SESSION] Jumlah pesan tertunda yang diterima setelah reconnect: "
        f"{len(missed_messages)}/3"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Eksperimen QoS 0/1/2 & Persistent Session MQTT")
    parser.add_argument("--host", default="127.0.0.1", help="Host broker Mosquitto.")
    parser.add_argument("--port", type=int, default=1883, help="Port broker Mosquitto.")
    parser.add_argument(
        "--mode",
        choices=["all", "qos", "persistent"],
        default="all",
        help="Jenis eksperimen yang dijalankan.",
    )
    parser.add_argument("--count", type=int, default=5, help="Jumlah pesan per level QoS.")
    parser.add_argument(
        "--client-id",
        default="esp32_irigasi_persistent_01",
        help="Client ID tetap untuk pembuktian Persistent Session.",
    )
    args = parser.parse_args()

    if args.mode in ("all", "qos"):
        run_qos_benchmark(args.host, args.port, args.count)
    if args.mode in ("all", "persistent"):
        run_persistent_session_demo(args.host, args.port, args.client_id)
