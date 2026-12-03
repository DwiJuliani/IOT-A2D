# Praktikum IoT Minggu 07 (Lab-5): CoAP (`aiocoap`) & Benchmarking Protokol (`tc netem`)

Proyek ini dibuat untuk memenuhi seluruh butir pada **Bagian 3.3 Ceklis Verifikasi Laboratorium & Komponen Penilaian Laporan Lab-5 (Bobot 2% NA)** pada *Panduan Praktikum Minggu 7 — Prodi S1 Informatika FT UNIB*.

---

## 📁 Struktur Direktori `week 7/`

```text
week 7/
├── README.md                              # Panduan 4 kontainer Docker, aiocoap, tc netem & C3 plotter
├── CEKLIS_VERIFIKASI.md                   # Ceklis Verifikasi Lab-5 (4 Poin & Komposisi Nilai RPS 5.5)
├── LAPORAN_PRAKTIKUM_WEEK_7.md            # Draf Laporan (Tabel hasil CSV, C3 Grafik, & C1–C6)
├── docker-compose.yml                     # Orkestrasi 4 kontainer Lab-5
├── coap_server/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── coap_server.py                     # /.well-known/core, /sensor/temp (Observe), /actuator/siren, /sensor/battery (C6)
├── http_server/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── http_server.py                     # Target HTTP/REST pembanding
├── mqtt_broker/
│   └── mosquitto.conf                     # Konfigurasi kontainer mqtt-broker
├── benchmark_runner/
│   ├── Dockerfile                         # Python + iproute2 (`tc netem`) dengan cap_add NET_ADMIN
│   ├── requirements.txt
│   ├── stats_utils.py                     # Fungsi P50, P95, Delivery Ratio, & CoRE Link parser
│   ├── coap_client.py                     # Uji /.well-known/core, PUT /actuator/siren, Observe & /sensor/battery
│   ├── netem_benchmark.py                 # Eksperimen tc netem (Skenario A, B, C) -> CSV + reset tc
│   └── plot_benchmark.py                  # Generator grafik C3 (P50/P95 RTT & Delivery Ratio %)
└── tests/
    └── test_week7_coap.py                 # Unit test parser CoRE Link & perhitungan statistik P50/P95
```

---

## 🚀 Langkah Menjalankan Eksperimen Lab-5

### 1. Jalankan Empat Kontainer Lab-5 (`coap-server`, `http-server`, `mqtt-broker`, `benchmark-runner`)
```bash
cd "week 7"
docker compose up -d --build
docker compose ps
```
Pastikan keempat kontainer berstatus **Up**.

### 2. Uji `/.well-known/core`, `PUT /actuator/siren`, `Observe`, & Resource C6 `/sensor/battery` (Butir 1 & 4)
```bash
docker compose exec benchmark-runner python coap_client.py
```
Skrip akan memverifikasi:
- `GET /.well-known/core` (mencantumkan `/sensor/temp`, `/actuator/siren`, dan `/sensor/battery`),
- `GET /sensor/battery` (**C6**),
- `PUT /actuator/siren` (`ON` → `OFF`, respons `2.04 Changed`),
- `Observe /sensor/temp` (menerima notifikasi berkala RFC 7641 tanpa galat).

### 3. Jalankan Eksperimen `tc netem` Skenario A, B, C & Simpan CSV (Butir 2)
```bash
docker compose exec benchmark-runner python netem_benchmark.py --samples 25
```
- **Skenario A (Baseline):** `0 ms delay, 0% loss`
- **Skenario B (Degraded):** `delay 100ms 20ms distribution normal loss 5%`
- **Skenario C (Severe WAN):** `delay 250ms 50ms distribution normal loss 15%`
- Hasil tersimpan otomatis di host pada folder `week 7/results/benchmark_raw.csv` dan `week 7/results/benchmark_summary.csv`.
- Blok `finally:` otomatis me-reset `tc qdisc del dev eth0 root`. Untuk verifikasi manual bahwa aturan `tc` bersih:
  ```bash
  docker compose exec benchmark-runner tc qdisc show dev eth0
  ```

### 4. Buat Grafik C3 (P50/P95 RTT & Delivery Ratio) (Butir 3)
```bash
docker compose exec benchmark-runner python plot_benchmark.py
```
Grafik tersimpan di `week 7/results/grafik_p50_p95_delivery.png`.

### 5. Uji Unit Statistik & CoRE Link Parser
```bash
cd "week 7"
python -m unittest discover -s tests -p "test_*.py" -v
```
