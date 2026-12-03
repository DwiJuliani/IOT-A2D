# Praktikum IoT Minggu 04: Edge Gateway, Serial Ingestion, Docker & Serialisasi Data

Proyek ini dibuat untuk memenuhi **Panduan Praktikum Minggu 4 (Formatif M4 / Persiapan Milestone 1)** pada mata kuliah Teknologi Internet of Things (IoT), Program Studi S1 Informatika FT UNIB.

---

## 📁 Struktur Direktori `week 4/`

```text
week 4/
├── README.md                                  # Panduan menjalankan Eksperimen 1–3 & demo asisten
├── CEKLIS_VERIFIKASI.md                       # Ceklis Verifikasi Laboratorium (Bagian 3.3)
├── LAPORAN_PRAKTIKUM_WEEK_4.md                # Lembar pengamatan Tabel 3.1–3.2 & Jawaban C1–C6
├── esp32_sender_wokwi/                        # Firmware pengirim serial UART ESP32 (PlatformIO + Arduino + Wokwi)
│   ├── src/main.cpp
│   ├── esp32_sender_wokwi.ino
│   ├── platformio.ini
│   ├── diagram.json
│   └── wokwi.toml
└── lab03_minggu_04_edge_gateway/              # Layanan Edge Gateway Python + Protobuf + Docker Compose
    ├── requirements.txt
    ├── simulated_sender.py                    # Simulator UART (PTY Linux/macOS & TCP Loopback Windows)
    ├── gateway_service.py                     # Serial ingestion, arsip CBOR (C3), MQTT bridge, retry loop (C5)
    ├── offline_store_forward.py               # Modul SQLite Offline Store-and-Forward FIFO (C6)
    ├── test_offline_store_forward.py          # Unit test untuk modul SQLite C6
    ├── telemetry.proto                        # Kontrak skema biner Protocol Buffers v3
    ├── benchmark_serialization.py             # Benchmark N=10.000 JSON vs CBOR vs Protobuf
    ├── Dockerfile
    ├── docker-compose.yml                     # Orkestrasi gateway-bridge + local-broker (Mosquitto :1883)
    ├── .dockerignore
    └── mosquitto/
        └── config/
            └── mosquitto.conf
```

---

## ⚙️ Prasyarat Perangkat Lunak

- **Python 3.10+** dengan pustaka di `lab03_minggu_04_edge_gateway/requirements.txt` (`pyserial`, `cbor2`, `protobuf`, `paho-mqtt`)
- **Protocol Buffers Compiler (`protoc`)** untuk kompilasi `telemetry.proto` secara lokal
- **Docker Engine & Docker Compose v2** untuk orkestrasi multi-kontainer (`gateway-bridge` + `local-broker`)
- *(Opsional Hardware/Simulasi)* **PlatformIO IDE** / **Wokwi Simulator** untuk `esp32_sender_wokwi/`

Instalasi dependensi Python lokal:
```bash
cd "week 4/lab03_minggu_04_edge_gateway"
pip install -r requirements.txt
```

---

## 🚀 Prosedur Pengujian Eksperimental (Eksperimen 1–3)

### Eksperimen 1 — Serial Ingestion (Mode Simulator Tanpa Hardware)

**Pada Linux / macOS (Mode PTY):**
1. Terminal 1 — Jalankan simulator untuk membuat port virtual `/dev/pts/X`:
   ```bash
   cd "week 4/lab03_minggu_04_edge_gateway"
   python3 simulated_sender.py --mode pty --corrupt-first
   ```
2. Terminal 2 — Arahkan `gateway_service.py` ke port `/dev/pts/X` yang tercetak:
   ```bash
   python3 gateway_service.py --port /dev/pts/X --no-mqtt
   ```

**Pada Windows (Mode TCP Loopback):**
1. Terminal 1 — Jalankan simulator TCP di port `9000`:
   ```powershell
   cd "week 4\lab03_minggu_04_edge_gateway"
   python simulated_sender.py --mode tcp --port 9000 --corrupt-first
   ```
2. Terminal 2 — Jalankan `gateway_service.py` ke `socket://127.0.0.1:9000`:
   ```powershell
   python gateway_service.py --port socket://127.0.0.1:9000 --no-mqtt
   ```

**Verifikasi C3 (Arsip CBOR 20 Rekaman):**
Biarkan `gateway_service.py` menerima minimal 20 rekaman (40 detik), lalu periksa ukuran `telemetry_archive.cbor`.

---

### Eksperimen 2 — Benchmark Serialisasi (JSON vs CBOR vs Protobuf)

Kompilasi skema `telemetry.proto` dan jalankan skrip benchmark ($N = 10.000$ iterasi):
```bash
cd "week 4/lab03_minggu_04_edge_gateway"
protoc --python_out=. telemetry.proto
python3 benchmark_serialization.py
```
Catat ukuran (Byte), waktu encode ($\mu\text{s}$), dan persentase reduksi ke **Tabel 3.1** pada [LAPORAN_PRAKTIKUM_WEEK_4.md](./LAPORAN_PRAKTIKUM_WEEK_4.md).

---

### Eksperimen 3 — Orkestrasi Multi-Kontainer Docker Compose

1. Jika memakai simulator di host (Windows/macOS/Linux), jalankan `simulated_sender.py --mode tcp --port 9000` di terminal terpisah.
   *(Jika memakai ESP32 fisik di Linux, pastikan pengguna berada di grup `dialout`, ubah `SERIAL_PORT=/dev/ttyUSB0`, dan buka komentar `devices:` pada `docker-compose.yml`.)*
2. Bangun dan jalankan stack Docker Compose (`gateway-bridge` + `local-broker`):
   ```bash
   cd "week 4/lab03_minggu_04_edge_gateway"
   docker compose up -d --build
   docker compose ps
   docker compose logs -f gateway-bridge
   ```
3. **Uji Ketahanan Koneksi (Tabel 3.2):**
   - Hentikan `simulated_sender.py` (atau cabut kabel USB ESP32) selama **10 detik**.
   - Amati log `gateway-bridge` tetap hidup dan menjalankan *retry loop* (*auto-reconnect*) tanpa crash.
   - Jalankan kembali `simulated_sender.py` (atau tancapkan USB kembali) dan amati pemulihan koneksi otomatis.

---

## 🧪 Pengujian Unit Offline Store-and-Forward (C6)

Untuk memverifikasi antrean FIFO SQLite `pending_telemetry` secara terisolasi:
```bash
cd "week 4/lab03_minggu_04_edge_gateway"
python -m unittest test_offline_store_forward.py -v
```
