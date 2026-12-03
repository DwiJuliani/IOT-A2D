# Repositori Praktikum IoT — Kelompok A2D

**Program Studi:** S1 Informatika, Fakultas Teknik, Universitas Bengkulu  
**Laboratorium:** Jaringan Komputer & Sistem Tertanam FT UNIB

Repositori ini berisi rangkaian proyek praktikum Internet of Things (IoT) berbasis **ESP32** yang telah dipisahkan rapi per minggu agar mudah dibuka, dikompilasi, dan disimulasikan secara mandiri.

---

## 👥 Anggota Kelompok A2D

| No | Nama Mahasiswa | NIM |
|:---:|---|:---:|
| 1 | **Dwi Juliani** | `G1A024084` |
| 2 | **Adiva Luthfiyyah Yulian** | `G1A024110` |
| 3 | **Agief Vemas A** | `G1A024037` |
| 4 | **Muhammad Jaka** | `G1A023042` |

---

## 📂 Daftar Proyek Per Minggu

| Folder | Modul | Topik & Fitur Utama | Dokumentasi / Laporan |
|---|---|---|---|
| **[`week-1/`](./week-1/README.md)** | Minggu 1 (Lab-0) | **Smart Lamp ESP32** — Sensor suara KY-038 (*double clap* non-blocking `millis()`), indikator LED & tombol manual/CLAP, demo mode *blocking* vs *non-blocking* (`B`/`N`), telemetri JSON (`ArduinoJson`), mode interval cepat/normal (C6), & simulasi Wokwi. | [Laporan Minggu 1](./week-1/docs/laporan_praktikum_minggu_1.md) |
| **[`week-2/`](./week-2/README.md)** | Minggu 2 (Lab-1) | **Irigasi Cerdas ESP32** — GPIO, ADC (`GPIO 34`), filter *Moving Average*, *Inverse Mapping*, perbandingan *Chattering* vs *Histeresis*, PWM LEDC, *Dry-Run Safety Cut-Off* (C6), & simulasi Wokwi. | [Laporan Minggu 2](./week-2/LAPORAN_PRAKTIKUM_WEEK_2.md) · [Ceklis Verifikasi](./week-2/CEKLIS_VERIFIKASI.md) |
| **[`week-3/`](./week-3/README.md)** | Minggu 3 (Lab-2) | **Monitoring Lingkungan ESP32** — Bus I2C (`0x3C` OLED SSD1306 & `0x76` BMP280), arsitektur FreeRTOS (*Task* & *Queue*), *Deep Sleep* (Timer & EXT0 `GPIO 33`), dan memori persisten `RTC_DATA_ATTR`. | [Laporan & Panduan Minggu 3](./week-3/LAPORAN_DAN_PANDUAN.md) |
| **[`week 4/`](./week%204/README.md)** | Minggu 4 (Formatif M4) | **Edge Gateway, Serial Ingestion, Docker & Serialisasi** — Komunikasi serial UART `pyserial`, simulator PTY/TCP (`simulated_sender.py`), benchmark JSON vs CBOR vs Protobuf (`telemetry.proto`), Docker Compose (`gateway-bridge` + Mosquitto), arsip CBOR (C3), & *Offline Store-and-Forward* SQLite (C6). | [Laporan Minggu 4](./week%204/LAPORAN_PRAKTIKUM_WEEK_4.md) · [Ceklis Verifikasi](./week%204/CEKLIS_VERIFIKASI.md) |
| **[`week 5/`](./week%205/README.md)** | Minggu 5 (Lab-3) | **HTTP/REST, WebSocket Full-Duplex & Wireshark** — Server FastAPI + validasi Pydantic (`201`/`422`), Dashboard Web real-time tanpa polling (`[WS-PUSH] + ACK`), inspeksi Wireshark (`HTTP 101`, `HTTP POST`, `WebSocket Text Frame`), `GET /api/v1/stats`, & *Auto-Flood Guard* (C6). | [Laporan Minggu 5](./week%205/LAPORAN_PRAKTIKUM_WEEK_5.md) · [Ceklis Verifikasi](./week%205/CEKLIS_VERIFIKASI.md) |
| **[`week 6/`](./week%206/README.md)** | Minggu 6 (Lab-4) | **Mosquitto Broker, ESP32 Pub/Sub, QoS & LWT** — Broker Mosquitto Docker, wildcard `+`/`#`, transaksi QoS `0/1/2`, *Persistent Session*, simulasi `--crash-after` LWT `RETAINED` ($\approx 1,5 \times T_{\text{KA}}$), & kendali LED irigasi ESP32 Wokwi + C6 Watchdog. | [Laporan Minggu 6](./week%206/LAPORAN_PRAKTIKUM_WEEK_6.md) · [Ceklis Verifikasi](./week%206/CEKLIS_VERIFIKASI.md) |
| **[`week 7/`](./week%207/README.md)** | Minggu 7 (Lab-5) | **CoAP (`aiocoap`) & Benchmarking Protokol (`tc netem`)** — 4 kontainer Docker (`coap-server`, `http-server`, `mqtt-broker`, `benchmark-runner`), `/.well-known/core`, `PUT /actuator/siren`, `Observe`, Skenario `tc netem` A/B/C → CSV, grafik P50/P95 & Delivery Ratio (C3), & resource `/sensor/battery` (C6). | [Laporan Minggu 7](./week%207/LAPORAN_PRAKTIKUM_WEEK_7.md) · [Ceklis Verifikasi](./week%207/CEKLIS_VERIFIKASI.md) |

---

## 🗂️ Struktur Direktori

```text
IOT-A2D/
├── README.md
├── .gitignore
├── IOT-A2D.code-workspace
├── build_all_pio.ps1
├── week-1/                  # Proyek Praktikum Minggu 1 (PlatformIO + Wokwi)
│   ├── src/main.cpp
│   ├── include/config.h
│   ├── diagram/
│   ├── docs/
│   ├── platformio.ini
│   ├── diagram.json
│   └── wokwi.toml
├── week-2/                  # Proyek Praktikum Minggu 2 (PlatformIO + Arduino IDE + Wokwi)
│   ├── src/main.cpp
│   ├── IOT_Week_2.ino
│   ├── CEKLIS_VERIFIKASI.md
│   ├── LAPORAN_PRAKTIKUM_WEEK_2.md
│   ├── platformio.ini
│   ├── diagram.json
│   └── wokwi.toml
├── week-3/                  # Proyek Praktikum Minggu 3 (PlatformIO + Arduino IDE)
│   ├── src/main.cpp
│   ├── include/config.h
│   ├── IOT_WEEK_3_INO/
│   ├── standalone_i2c_scanner/
│   ├── LAPORAN_DAN_PANDUAN.md
│   └── platformio.ini
├── week 4/                  # Proyek Praktikum Minggu 4 (Edge Gateway, Docker, Protobuf, ESP32)
│   ├── esp32_sender_wokwi/
│   ├── lab03_minggu_04_edge_gateway/
│   ├── CEKLIS_VERIFIKASI.md
│   ├── LAPORAN_PRAKTIKUM_WEEK_4.md
│   └── README.md
├── week 5/                  # Proyek Praktikum Minggu 5 (FastAPI, WebSocket Full-Duplex, ESP32)
│   ├── server/
│   ├── esp32_http_ws_client/
│   ├── simulator_device.py
│   ├── CEKLIS_VERIFIKASI.md
│   ├── LAPORAN_PRAKTIKUM_WEEK_5.md
│   └── README.md
├── week 6/                  # Proyek Praktikum Minggu 6 (Mosquitto Docker, QoS, LWT, ESP32 Wokwi)
│   ├── mosquitto_broker/
│   ├── mqtt_experiments/
│   ├── esp32_mqtt_irrigation/
│   ├── CEKLIS_VERIFIKASI.md
│   ├── LAPORAN_PRAKTIKUM_WEEK_6.md
│   └── README.md
└── week 7/                  # Proyek Praktikum Minggu 7 (4 Kontainer CoAP aiocoap + tc netem)
    ├── coap_server/
    ├── http_server/
    ├── mqtt_broker/
    ├── benchmark_runner/
    ├── tests/
    ├── docker-compose.yml
    ├── CEKLIS_VERIFIKASI.md
    ├── LAPORAN_PRAKTIKUM_WEEK_7.md
    └── README.md
```

---

## 🚀 Cara Menjalankan Salah Satu Minggu di VS Code

Repositori ini dilengkapi **`IOT-A2D.code-workspace`** agar seluruh proyek **PlatformIO** (`week-1`, `week-2`, `week-3`, `week 4/esp32_sender_wokwi`, `week 5/esp32_http_ws_client`, `week 6/esp32_mqtt_irrigation`) serta proyek Python/Docker langsung terdeteksi di VS Code:
1. Clone repositori ini:
   ```bash
   git clone https://github.com/DwiJuliani/IOT-A2D.git
   ```
2. Di VS Code, pilih **File → Open Workspace from File...** lalu buka [`IOT-A2D.code-workspace`](./IOT-A2D.code-workspace) (atau buka langsung folder spesifik minggu seperti `week-1`).
3. Jalankan **Build / Upload** melalui ekstensi **PlatformIO IDE** (atau jalankan `.\build_all_pio.ps1` di PowerShell untuk membangun seluruh firmware Week 1–6), jalankan simulasi **Wokwi** (untuk `week-1`, `week-2`, `week 4`, `week 5`, dan `week 6`), atau ikuti panduan Python/Docker pada masing-masing `README.md`.
