# CEKLIS VERIFIKASI LABORATORIUM — PRAKTIKUM MINGGU 7 (LAB-5)

**Mata Kuliah** : Teknologi Internet of Things (IoT)  
**Modul**       : Panduan Praktikum Minggu 7 — Lab-5: CoAP (`aiocoap`) & Benchmarking Protokol (`tc netem`)  
**Program Studi**: S1 Informatika, Fakultas Teknik, Universitas Bengkulu  
**Bobot Nilai** : 2% Nilai Akhir (NA)  

---

## 3.3 Ceklis Verifikasi Laboratorium & Komponen Penilaian Laporan Lab-5 (Bobot 2% NA)

| No | Unjuk Kerja yang Diverifikasi Asisten Laboratorium | Status | Paraf Asisten |
|:--:|:---|:---:|:---:|
| **1** | Empat kontainer Lab-5 aktif; uji `/.well-known/core`, `PUT /actuator/siren`, dan **Observe** berjalan tanpa galat. | ☐ Lulus | ____________ |
| **2** | Eksperimen `tc netem` (Skenario A, B, C) berhasil dijalankan, data tersimpan ke CSV, dan aturan `tc` telah di-reset. | ☐ Lulus | ____________ |
| **3** | Grafik P50/P95 RTT & Delivery Ratio (C3) tersaji lengkap dan interpretasi perbandingan protokol valid secara statistik. | ☐ Lulus | ____________ |
| **4** | Resource baru C6 (`/sensor/battery`) terdaftar di `/.well-known/core` dan kode + laporan telah di-*push* ke Git kelompok. | ☐ Lulus | ____________ |

> **Komposisi Nilai Lab-5 (Sesuai RPS Bagian 5.5):**  
> Validitas eksperimen Docker/`aiocoap`/`tc netem` & bukti log (**40%**) · Data CSV, grafik & analisis C1–C6 (**30%**) · Kualitas kode & Git (**20%**) · Format laporan & ketepatan waktu (**10%**).

---

## 🎯 Panduan Demonstrasi ke Asisten Laboratorium

1. **Butir 1 — Empat Kontainer Aktif & Uji CoAP Dasar:**
   - Jalankan `docker compose ps` untuk menunjukkan keempat kontainer (`lab5-coap-server`, `lab5-http-server`, `lab5-mqtt-broker`, `lab5-benchmark-runner`) berstatus `Up`.
   - Jalankan `docker compose exec benchmark-runner python coap_client.py` dan tunjukkan `GET /.well-known/core`, `PUT /actuator/siren`, dan `Observe /sensor/temp` sukses tanpa error.
2. **Butir 2 — Eksperimen `tc netem` (Skenario A, B, C) → CSV & Reset `tc`:**
   - Jalankan `docker compose exec benchmark-runner python netem_benchmark.py --samples 25`.
   - Tunjukkan file `results/benchmark_raw.csv` dan `results/benchmark_summary.csv` yang tercipta, lalu jalankan `docker compose exec benchmark-runner tc qdisc show dev eth0` untuk membuktikan aturan `tc` telah kembali normal/di-reset.
3. **Butir 3 — Grafik C3 (P50/P95 RTT & Delivery Ratio):**
   - Jalankan `docker compose exec benchmark-runner python plot_benchmark.py` dan buka `results/grafik_p50_p95_delivery.png` di hadapan asisten.
4. **Butir 4 — Resource C6 `/sensor/battery` & Git Push:**
   - Tunjukkan kemunculan `</sensor/battery>;rt="sensor.battery";if="sensor";ct="50";obs` pada hasil `/.well-known/core` dan respons JSON-nya, lalu tampilkan riwayat commit Git (`git log --oneline`).
