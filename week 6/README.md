# Praktikum IoT Minggu 06 (Lab-4): Mosquitto Broker, ESP32 Pub/Sub, QoS & LWT

Proyek ini dibuat untuk memenuhi seluruh butir pada **Bagian 3.3 Ceklis Verifikasi Laboratorium & Komponen Penilaian Laporan Lab-4 (Bobot 2% NA)** pada *Panduan Praktikum Minggu 6 — Prodi S1 Informatika FT UNIB*.

---

## 📁 Struktur Direktori `week 6/`

```text
week 6/
├── README.md                              # Panduan Docker Mosquitto, CLI/MQTT Explorer, Wokwi & Demo
├── CEKLIS_VERIFIKASI.md                   # Ceklis Verifikasi Lab-4 (4 Poin & Komposisi Nilai RPS 5.5)
├── LAPORAN_PRAKTIKUM_WEEK_6.md            # Draf Laporan (Tabel 3.1–3.2 & Analisis C1–C6)
├── mosquitto_broker/                      # Broker Mosquitto Docker (port 1883 & WS 9001 + Persistence)
│   ├── docker-compose.yml
│   └── mosquitto/
│       └── config/
│           └── mosquitto.conf
├── mqtt_experiments/                      # Skrip eksperimen Python (Wildcard +/#, QoS 0/1/2, Persistent, LWT)
│   ├── requirements.txt
│   ├── topic_wildcard_demo.py
│   ├── qos_persistent_demo.py
│   ├── lwt_crash_simulator.py
│   └── test_week6_mqtt.py
└── esp32_mqtt_irrigation/                 # Firmware ESP32 Wokwi (Kendali LED Irigasi + C6 Watchdog)
    ├── include/config.h
    ├── src/main.cpp
    ├── esp32_mqtt_irrigation.ino
    ├── platformio.ini
    ├── diagram.json
    └── wokwi.toml
```

---

## 🚀 Langkah Menjalankan Eksperimen Lab-4

### 1. Jalankan Broker Mosquitto Docker (Butir 1)
```bash
cd "week 6/mosquitto_broker"
docker compose up -d
docker compose ps
docker compose logs -f mosquitto
```
Hubungkan **MQTT Explorer** ke `127.0.0.1` port `1883` (subscribe `#` untuk memantau seluruh hirarki topik).

### 2. Instal Dependensi Python Eksperimen
```bash
cd "week 6/mqtt_experiments"
pip install -r requirements.txt
```

### 3. Uji Pencocokan Wildcard `+` dan `#` (Butir 1)
```bash
python topic_wildcard_demo.py --host 127.0.0.1 --port 1883
```
- `unib/iot/irigasi/+/suhu` hanya mencocokkan topik suhu per zona.
- `unib/iot/irigasi/#` mencocokkan seluruh sub-topik di bawah `irigasi/`.

### 4. Uji Transaksi QoS 0/1/2 & Persistent Session (Butir 2 — Tabel 3.1 & 3.2)
```bash
python qos_persistent_demo.py --host 127.0.0.1 --port 1883 --mode all
```
Amati log `docker compose logs mosquitto` untuk melihat jabat tangan `PUBACK` (QoS 1), `PUBREC`/`PUBREL`/`PUBCOMP` (QoS 2), serta antrean pesan *offline* yang langsung dikirim ulang saat klien `clean_session=False` terhubung kembali.

### 5. Uji LWT `offline` `RETAINED` pada $\approx 1,5 \times T_{\text{KA}}$ (Butir 3)
Buka 2 terminal:
- **Terminal 1 (Watcher):**
  ```bash
  python lwt_crash_simulator.py --watch
  ```
- **Terminal 2 (Node dengan `--crash-after` dan Keep-Alive $T_{\text{KA}} = 10\text{ s}$):**
  ```bash
  python lwt_crash_simulator.py --keepalive 10 --crash-after 6
  ```
Setelah soket diputus paksa pada detik ke-6 tanpa paket `DISCONNECT`, broker akan memicu LWT `"offline"` berstatus `RETAINED` tepat setelah $\approx 15\text{ detik}$ ($1,5 \times 10\text{ s}$).

### 6. Kendali LED Irigasi ESP32 Wokwi + Modifikasi C6 (Butir 4)
1. Buka `week 6/esp32_mqtt_irrigation` di VS Code (PlatformIO + Wokwi Simulator).
   *(Catatan: Pada Wokwi Cloud, biarkan `MQTT_HOST` memakai `"broker.hivemq.com"` atau arahkan ke IP/tunnel broker Anda, lalu hubungkan MQTT Explorer ke broker yang sama).*
2. Dari **MQTT Explorer**, publish ke topik:
   - `unib/iot/irigasi/esp32_01/led/cmd` → payload `ON` atau `OFF` atau `{"led":"ON","duration_s":15}`
   - `unib/iot/irigasi/esp32_01/mode/cmd` → payload `AUTO` atau `MANUAL`
3. Amati LED Irigasi (`GPIO 4`) menyala/mati dan status *retained* terbarui di `unib/iot/irigasi/esp32_01/led/state`. Jika melewati batas *watchdog* (`25s` default atau `duration_s`), **Modifikasi C6** otomatis memutus LED Irigasi (`OFF`) dan menyalakan LED Alert (`GPIO 18`).

### 7. Uji Unit Logika Wildcard & LWT
```bash
cd "week 6/mqtt_experiments"
python -m unittest test_week6_mqtt.py -v
```
