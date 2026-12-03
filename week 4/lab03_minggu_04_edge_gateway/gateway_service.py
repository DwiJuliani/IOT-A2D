"""Edge Gateway Serial Ingestion, Serialisasi (CBOR/Protobuf), MQTT Bridge & Store-and-Forward."""

import argparse
import json
import os
import signal
import sys
import time
from typing import Optional

import cbor2
import paho.mqtt.client as mqtt
import serial

from offline_store_forward import (
    count_pending_telemetry,
    enqueue_pending_telemetry,
    flush_pending_telemetry,
    init_store_db,
)

try:
    import telemetry_pb2
except ImportError:
    telemetry_pb2 = None


RUNNING = True


def _handle_signal(signum, frame):
    global RUNNING
    RUNNING = False


class MqttBridgeClient:
    """Pembungkus klien paho-mqtt dengan pelacakan status koneksi."""

    def __init__(self, host: str, port: int, topic: str) -> None:
        self.host = host
        self.port = port
        self.topic = topic
        self.connected = False

        if hasattr(mqtt, "CallbackAPIVersion"):
            self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
            self.client.on_connect = self._on_connect_v2
            self.client.on_disconnect = self._on_disconnect_v2
        else:
            self.client = mqtt.Client()
            self.client.on_connect = self._on_connect_v1
            self.client.on_disconnect = self._on_disconnect_v1

        self.client.reconnect_delay_set(min_delay=1, max_delay=10)

    def _on_connect_v1(self, client, userdata, flags, rc):
        self.connected = rc == 0
        state = "TERHUBUNG" if self.connected else f"GAGAL (rc={rc})"
        print(f"[MQTT] Koneksi ke {self.host}:{self.port} -> {state}")

    def _on_disconnect_v1(self, client, userdata, rc):
        self.connected = False
        print(f"[MQTT] Terputus dari broker (rc={rc}). Menunggu reconnect otomatis...")

    def _on_connect_v2(self, client, userdata, flags, reason_code, properties):
        self.connected = not reason_code.is_failure
        state = "TERHUBUNG" if self.connected else f"GAGAL ({reason_code})"
        print(f"[MQTT] Koneksi ke {self.host}:{self.port} -> {state}")

    def _on_disconnect_v2(self, client, userdata, disconnect_flags, reason_code, properties):
        self.connected = False
        print(f"[MQTT] Terputus dari broker ({reason_code}). Menunggu reconnect otomatis...")

    def start(self) -> None:
        try:
            self.client.connect_async(self.host, self.port, keepalive=30)
            self.client.loop_start()
        except OSError as exc:
            print(f"[MQTT] Gagal inisialisasi koneksi broker ({exc}). Mode buffer offline aktif.")
            self.client.loop_start()

    def stop(self) -> None:
        self.client.loop_stop()
        try:
            self.client.disconnect()
        except Exception:
            pass

    def publish_bytes(self, payload: bytes, subtopic: str = "") -> bool:
        if not self.connected:
            return False
        target_topic = f"{self.topic}/{subtopic}" if subtopic else self.topic
        try:
            info = self.client.publish(target_topic, payload=payload, qos=1)
            return info.rc == mqtt.MQTT_ERR_SUCCESS
        except Exception as exc:
            print(f"[MQTT] Gagal publish ke {target_topic}: {exc}")
            return False


def encode_protobuf(record: dict, fallback_seq: int) -> Optional[bytes]:
    """Konversi dict telemetri JSON ke biner Protocol Buffers v3."""
    if telemetry_pb2 is None:
        return None
    pkt = telemetry_pb2.TelemetryPacket(
        node_id=str(record.get("node_id", "ESP32_UNIB_01")),
        timestamp=int(record.get("timestamp", int(time.time()))),
        seq=int(record.get("seq", fallback_seq)),
        temp=float(record.get("temp", 0.0)),
        hum=float(record.get("hum", 0.0)),
        lux=int(record.get("lux", 0)),
        battery=float(record.get("battery", 0.0)),
        status=str(record.get("status", "ONLINE")),
    )
    return pkt.SerializeToString()


def archive_to_cbor(record: dict, archive_path: str) -> int:
    """C3: Konversi rekaman JSON menjadi CBOR dan arsipkan ke berkas biner lokal."""
    parent = os.path.dirname(archive_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    cbor_bytes = cbor2.dumps(record)
    with open(archive_path, "ab") as f:
        f.write(cbor_bytes)
        f.flush()
    return len(cbor_bytes)


def _is_socket_eof(ser: serial.Serial) -> bool:
    """Deteksi EOF pada pyserial socket:// ketika peer menutup koneksi TCP."""
    sock = getattr(ser, "_socket", None)
    if sock is None:
        return False
    try:
        sock.setblocking(False)
        peek = sock.recv(1, getattr(os, "MSG_PEEK", 2))
        return peek == b""
    except BlockingIOError:
        return False
    except OSError:
        return True
    finally:
        try:
            sock.settimeout(ser.timeout)
        except OSError:
            pass


def open_serial_connection(port: str, baudrate: int) -> serial.Serial:
    """Buka koneksi serial fisik (/dev/ttyUSB0, COMx, /dev/pts/X) atau socket://."""
    return serial.serial_for_url(port, baudrate=baudrate, timeout=2.0)


def run_gateway(args: argparse.Namespace) -> None:
    db_parent = os.path.dirname(args.sqlite_db)
    if db_parent:
        os.makedirs(db_parent, exist_ok=True)
    db_conn = init_store_db(args.sqlite_db)

    mqtt_client = None
    if not args.no_mqtt:
        mqtt_client = MqttBridgeClient(args.mqtt_host, args.mqtt_port, args.mqtt_topic)
        mqtt_client.start()

    if telemetry_pb2 is None:
        print(
            "[WARN] Modul 'telemetry_pb2' belum dikompilasi. "
            "Jalankan 'protoc --python_out=. telemetry.proto' untuk mengaktifkan Protobuf."
        )

    seq_fallback = 0
    archive_count = 0
    ser: Optional[serial.Serial] = None

    print(
        f"[GATEWAY] Memulai ingestion serial='{args.port}' @ {args.baud} baud | "
        f"format='{args.format}' | cbor_archive='{args.cbor_archive}'"
    )

    try:
        while RUNNING:
            if ser is None or not ser.is_open:
                try:
                    ser = open_serial_connection(args.port, args.baud)
                    print(f"[SERIAL] Terhubung ke sumber serial: {args.port}")
                except (serial.SerialException, OSError) as exc:
                    print(
                        f"[SERIAL] Menunggu perangkat/simulator ({args.port}): {exc}. "
                        f"Coba ulang dalam {args.reconnect_delay}s..."
                    )
                    time.sleep(args.reconnect_delay)
                    continue

            try:
                raw_line = ser.readline()
            except (serial.SerialException, OSError) as exc:
                print(f"[SERIAL] Koneksi serial terputus ({exc}). Melakukan auto-reconnect...")
                try:
                    ser.close()
                except Exception:
                    pass
                ser = None
                time.sleep(args.reconnect_delay)
                continue

            if not raw_line:
                if _is_socket_eof(ser):
                    print("[SERIAL] Peer socket serial menutup koneksi (EOF). Auto-reconnect...")
                    ser.close()
                    ser = None
                    time.sleep(args.reconnect_delay)
                continue

            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line:
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                print(f"[SERIAL] Potongan frame tidak valid dibuang (JSONDecodeError): {exc} | raw={line!r}")
                continue

            if not isinstance(record, dict):
                print(f"[SERIAL] Payload bukan objek JSON, dilewati: {record!r}")
                continue

            seq_fallback += 1
            cbor_size = archive_to_cbor(record, args.cbor_archive)
            archive_count += 1
            cbor_bytes = cbor2.dumps(record)
            proto_bytes = encode_protobuf(record, seq_fallback)

            print(
                f"[INGEST] node={record.get('node_id')} seq={record.get('seq', seq_fallback)} "
                f"temp={record.get('temp')}C hum={record.get('hum')}% | "
                f"JSON={len(line)}B CBOR={cbor_size}B "
                f"Proto={len(proto_bytes) if proto_bytes is not None else 'N/A'}B "
                f"(arsip={archive_count})"
            )

            if mqtt_client is None:
                continue

            # Pilih muatan utama untuk diterbitkan ke local-broker Mosquitto
            if args.format == "protobuf" and proto_bytes is not None:
                outbound_payload = proto_bytes
            elif args.format == "cbor":
                outbound_payload = cbor_bytes
            else:
                outbound_payload = line.encode("utf-8")

            node_topic = str(record.get("node_id", "unknown"))

            # C6: Jika ada buffer offline tertunda dan broker aktif, flush FIFO lebih dulu
            if mqtt_client.connected and count_pending_telemetry(db_conn) > 0:
                flushed = flush_pending_telemetry(
                    db_conn, lambda payload: mqtt_client.publish_bytes(payload, "replay")
                )
                if flushed > 0:
                    print(
                        f"[STORE-FORWARD] {flushed} paket tertunda terkirim FIFO. "
                        f"Sisa buffer: {count_pending_telemetry(db_conn)}"
                    )

            sent = mqtt_client.publish_bytes(outbound_payload, node_topic)
            if not sent and proto_bytes is not None:
                row_id = enqueue_pending_telemetry(db_conn, proto_bytes)
                print(
                    f"[STORE-FORWARD] Broker offline/gagal publish. "
                    f"Payload Protobuf disimpan ke SQLite (id={row_id}, "
                    f"total_pending={count_pending_telemetry(db_conn)})."
                )
    finally:
        if ser is not None and ser.is_open:
            ser.close()
        if mqtt_client is not None:
            mqtt_client.stop()
        db_conn.close()
        print("[GATEWAY] Layanan gateway berhenti dengan bersih.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Edge Gateway Serial-to-MQTT + CBOR Archive + SQLite Store-and-Forward"
    )
    parser.add_argument(
        "--port",
        default=os.getenv("SERIAL_PORT", "socket://127.0.0.1:9000"),
        help="Port serial (/dev/ttyUSB0, COM3, /dev/pts/X, atau socket://host:port).",
    )
    parser.add_argument(
        "--baud",
        type=int,
        default=int(os.getenv("SERIAL_BAUD", "115200")),
        help="Baud rate UART (wajib identik dengan ESP32: 115200).",
    )
    parser.add_argument(
        "--mqtt-host",
        default=os.getenv("MQTT_HOST", "localhost"),
        help="Hostname broker Mosquitto.",
    )
    parser.add_argument(
        "--mqtt-port",
        type=int,
        default=int(os.getenv("MQTT_PORT", "1883")),
        help="Port broker Mosquitto.",
    )
    parser.add_argument(
        "--mqtt-topic",
        default=os.getenv("MQTT_TOPIC", "iot/telemetry"),
        help="Prefix topik MQTT.",
    )
    parser.add_argument(
        "--format",
        choices=["protobuf", "cbor", "json"],
        default=os.getenv("PAYLOAD_FORMAT", "protobuf"),
        help="Format serialisasi outbound MQTT.",
    )
    parser.add_argument(
        "--cbor-archive",
        default=os.getenv("CBOR_ARCHIVE_PATH", "telemetry_archive.cbor"),
        help="Path berkas arsip CBOR lokal (Pertanyaan C3).",
    )
    parser.add_argument(
        "--sqlite-db",
        default=os.getenv("SQLITE_DB_PATH", "offline_buffer.db"),
        help="Path database SQLite Offline Store-and-Forward (Pertanyaan C6).",
    )
    parser.add_argument(
        "--reconnect-delay",
        type=float,
        default=2.0,
        help="Jeda retry loop serial (detik) saat kabel/simulator terputus.",
    )
    parser.add_argument(
        "--no-mqtt",
        action="store_true",
        help="Jalankan mode Eksperimen 1 (serial ingestion & arsip CBOR tanpa koneksi MQTT).",
    )
    return parser.parse_args()


def main() -> None:
    signal.signal(signal.SIGINT, _handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_signal)

    args = parse_args()
    run_gateway(args)


if __name__ == "__main__":
    main()
