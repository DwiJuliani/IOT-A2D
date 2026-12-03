"""Eksperimen 1: Pencocokan Wildcard MQTT (+ dan #) pada Broker Mosquitto."""

import argparse
import json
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


def match_topic_filter(topic_filter: str, topic_name: str) -> bool:
    """Implementasi pencocokan wildcard MQTT '+' dan '#' sesuai spesifikasi OASIS MQTT."""
    if not topic_filter or not topic_name:
        return False
    # Topik berawalan '$' tidak boleh dicocokkan oleh wildcard awal '#' atau '+'
    if topic_name.startswith("$") and topic_filter[0] in ("#", "+"):
        return False

    f_levels = topic_filter.split("/")
    t_levels = topic_name.split("/")

    for idx, f_part in enumerate(f_levels):
        if f_part == "#":
            return idx == len(f_levels) - 1
        if idx >= len(t_levels):
            return False
        if f_part != "+" and f_part != t_levels[idx]:
            return False

    return len(f_levels) == len(t_levels)


def run_wildcard_demo(host: str, port: int) -> None:
    plus_filter = "unib/iot/irigasi/+/suhu"
    hash_filter = "unib/iot/irigasi/#"

    sub_plus = make_client("lab4_sub_plus")
    sub_hash = make_client("lab4_sub_hash")
    pub = make_client("lab4_pub_wildcard")

    received_plus = []
    received_hash = []

    def on_msg_plus(client, userdata, msg):
        line = f"{msg.topic} -> {msg.payload.decode()}"
        received_plus.append(line)
        print(f"[WILDCARD '+'] ({plus_filter}) COCOK: {line}")

    def on_msg_hash(client, userdata, msg):
        line = f"{msg.topic} -> {msg.payload.decode()}"
        received_hash.append(line)
        print(f"[WILDCARD '#'] ({hash_filter}) COCOK: {line}")

    sub_plus.on_message = on_msg_plus
    sub_hash.on_message = on_msg_hash

    sub_plus.connect(host, port, keepalive=30)
    sub_hash.connect(host, port, keepalive=30)
    sub_plus.subscribe(plus_filter, qos=1)
    sub_hash.subscribe(hash_filter, qos=1)
    sub_plus.loop_start()
    sub_hash.loop_start()
    time.sleep(0.5)

    pub.connect(host, port, keepalive=30)
    pub.loop_start()

    sample_messages = [
        ("unib/iot/irigasi/zona1/suhu", {"zona": 1, "temp": 29.4}),
        ("unib/iot/irigasi/zona1/kelembaban", {"zona": 1, "hum": 76.2}),
        ("unib/iot/irigasi/zona2/suhu", {"zona": 2, "temp": 30.1}),
        ("unib/iot/irigasi/zona2/pompa/status", {"zona": 2, "pump": "ON"}),
    ]

    for topic, data in sample_messages:
        payload = json.dumps(data)
        info = pub.publish(topic, payload=payload, qos=1)
        info.wait_for_publish()
        print(f"[PUBLISH] {topic} => {payload}")
        time.sleep(0.3)

    time.sleep(0.8)
    print("\n=== Ringkasan Pencocokan Wildcard ===")
    print(f"Filter '+' ({plus_filter}) menerima {len(received_plus)} pesan (hanya level 'suhu').")
    print(f"Filter '#' ({hash_filter}) menerima {len(received_hash)} pesan (seluruh sub-tree).")

    pub.loop_stop()
    sub_plus.loop_stop()
    sub_hash.loop_stop()
    pub.disconnect()
    sub_plus.disconnect()
    sub_hash.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Demo Pencocokan Wildcard MQTT + dan #")
    parser.add_argument("--host", default="127.0.0.1", help="Host broker Mosquitto.")
    parser.add_argument("--port", type=int, default=1883, help="Port broker Mosquitto.")
    args = parser.parse_args()
    run_wildcard_demo(args.host, args.port)
