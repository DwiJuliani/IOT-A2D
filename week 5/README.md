# Praktikum IoT Minggu 05 (Lab-3): HTTP/REST, WebSocket Full-Duplex & Wireshark

Proyek ini dibuat untuk memenuhi seluruh butir pada **Bagian 3.3 Ceklis Verifikasi Laboratorium & Komponen Penilaian Laporan Lab-3 (Bobot 2% NA)** pada *Panduan Praktikum Minggu 5 — Prodi S1 Informatika FT UNIB*.

---

## 📁 Struktur Direktori `week 5/`

```text
week 5/
├── README.md                            # Panduan menjalankan FastAPI, simulator, Wireshark & demo asisten
├── CEKLIS_VERIFIKASI.md                 # Ceklis Verifikasi Lab-3 (4 Poin & Komposisi Nilai RPS 5.5)
├── LAPORAN_PRAKTIKUM_WEEK_5.md          # Draf Laporan (Tabel 3.1–3.2 & Analisis C1–C6)
├── simulator_device.py                  # Simulator ESP32 (HTTP POST + WebSocket [WS-PUSH] & ACK)
├── server/
│   ├── main.py                          # Server FastAPI: REST (201/422), WS Full-Duplex, /api/v1/stats & Auto-Flood Guard
│   ├── requirements.txt
│   ├── test_week5_api.py                # Unit & API test otomatis
│   └── static/
│       └── index.html                   # Dashboard Web real-time tanpa polling ([WS-PUSH] + ACK)
└── esp32_http_ws_client/                # Firmware ESP32 (PlatformIO + Arduino IDE + Wokwi)
    ├── include/config.h
    ├── src/main.cpp
    ├── esp32_http_ws_client.ino
    ├── platformio.ini
    ├── diagram.json
    └── wokwi.toml
```

---

## 🚀 Cara Menjalankan & Menguji

### 1. Jalankan Server FastAPI & Dashboard Web
```bash
cd "week 5/server"
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
Buka di browser:
- **Dashboard Web (Full-Duplex):** `http://127.0.0.1:8000/`
- **Swagger UI (Uji HTTP 201 & 422):** `http://127.0.0.1:8000/docs`
- **Statistik C6:** `http://127.0.0.1:8000/api/v1/stats`

### 2. Jalankan Simulator Perangkat (Tanpa Hardware ESP32)
Di terminal baru:
```bash
cd "week 5"
python simulator_device.py --host 127.0.0.1 --port 8000 --test-422 --flood-after 6
```
Simulator akan:
- Mengirim telemetri ke `POST /api/v1/telemetry` setiap 2 detik (`HTTP 201`),
- Menguji 1 payload tidak valid pada siklus ke-2 (`HTTP 422`),
- Terhubung via WebSocket (`ws://127.0.0.1:8000/ws/device/ESP32_UNIB_01` → `HTTP 101`),
- Menerima perintah `[WS-PUSH]` saat tombol pompa di Dashboard ditekan dan langsung membalas `ACK`,
- Memicu lonjakan ketinggian air (`>= 80 cm`) pada siklus ke-6 untuk menguji **Auto-Flood Guard**.

### 3. Uji Perangkat Keras ESP32 (`esp32_http_ws_client/`)
1. Ubah `WIFI_SSID`, `WIFI_PASSWORD`, dan `SERVER_HOST` (IP LAN laptop/server Anda) di `esp32_http_ws_client/include/config.h`.
2. Build & upload melalui **PlatformIO IDE** (atau buka `esp32_http_ws_client.ino` di Arduino IDE).
3. Putar potensiometer pada `GPIO 34` untuk mengubah ketinggian air simulasi; amati LED Relay Pompa (`GPIO 4`) dan LED Alarm Flood Guard (`GPIO 18`).

### 4. Inspeksi Paket di Wireshark
1. Buka **Wireshark**, pilih antarmuka **Adapter for loopback traffic capture** (jika uji lokal `127.0.0.1`) atau **Wi-Fi** (jika pakai ESP32 fisik).
2. Gunakan *display filter*:
   ```text
   tcp.port == 8000 && (http || websocket)
   ```
3. Amati dan catat ke **Tabel 3.1**:
   - `HTTP/1.1 101 Switching Protocols` (saat Dashboard / Device membuka WebSocket),
   - `POST /api/v1/telemetry HTTP/1.1` + respons `201 Created` / `422 Unprocessable Entity`,
   - `WebSocket Text Frame` (`[WS-PUSH]` dan `ACK`).

### 5. Pengujian Unit Otomatis
```bash
cd "week 5/server"
python -m unittest test_week5_api.py -v
```
