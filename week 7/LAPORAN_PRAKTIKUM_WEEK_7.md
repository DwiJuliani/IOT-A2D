# LAPORAN PRAKTIKUM TEKNOLOGI INTERNET OF THINGS (IoT)
## MODUL LAB-5 (MINGGU 7): CoAP (`aiocoap`) & BENCHMARKING PROTOKOL (`tc netem`)

**Program Studi:** S1 Informatika, Fakultas Teknik, Universitas Bengkulu  
**Laboratorium:** Jaringan Komputer & Sistem Tertanam FT UNIB  
**Modul:** Lab-5 — CoAP (`aiocoap`) & Benchmarking Protokol (`tc netem`) (Bobot 2% NA)  

---

### IDENTITAS KELOMPOK A2D

| No | Nama Mahasiswa | NIM |
|:---:|---|:---:|
| 1 | **Dwi Juliani** | `G1A024084` |
| 2 | **Adiva Luthfiyyah Yulian** | `G1A024110` |
| 3 | **Agief Vemas A** | `G1A024037` |
| 4 | **Muhammad Jaka** | `G1A023042` |

---

## 3.1 Ringkasan Data Eksperimen CSV (`tc netem` Skenario A, B, C)

> *Catatan: Isi nilai tabel di bawah dari berkas `results/benchmark_summary.csv` setelah menjalankan `netem_benchmark.py`, serta lampirkan gambar `results/grafik_p50_p95_delivery.png`.*

| Skenario | Protokol | Delivery Ratio (%) | P50 RTT (ms) | P95 RTT (ms) | Mean RTT (ms) |
|:---:|:---|:---:|:---:|:---:|:---:|
| **A** (Baseline: 0ms, 0% loss) | `CoAP_CON` | *[isi]* | *[isi]* | *[isi]* | *[isi]* |
| **A** (Baseline: 0ms, 0% loss) | `CoAP_NON` | *[isi]* | *[isi]* | *[isi]* | *[isi]* |
| **A** (Baseline: 0ms, 0% loss) | `MQTT_QoS1` | *[isi]* | *[isi]* | *[isi]* | *[isi]* |
| **A** (Baseline: 0ms, 0% loss) | `HTTP_POST` | *[isi]* | *[isi]* | *[isi]* | *[isi]* |
| **B** (Delay 100ms, Loss 5%) | `CoAP_CON` | *[isi]* | *[isi]* | *[isi]* | *[isi]* |
| **B** (Delay 100ms, Loss 5%) | `CoAP_NON` | *[isi]* | *[isi]* | *[isi]* | *[isi]* |
| **B** (Delay 100ms, Loss 5%) | `MQTT_QoS1` | *[isi]* | *[isi]* | *[isi]* | *[isi]* |
| **B** (Delay 100ms, Loss 5%) | `HTTP_POST` | *[isi]* | *[isi]* | *[isi]* | *[isi]* |
| **C** (Delay 250ms, Loss 15%) | `CoAP_CON` | *[isi]* | *[isi]* | *[isi]* | *[isi]* |
| **C** (Delay 250ms, Loss 15%) | `CoAP_NON` | *[isi]* | *[isi]* | *[isi]* | *[isi]* |
| **C** (Delay 250ms, Loss 15%) | `MQTT_QoS1` | *[isi]* | *[isi]* | *[isi]* | *[isi]* |
| **C** (Delay 250ms, Loss 15%) | `HTTP_POST` | *[isi]* | *[isi]* | *[isi]* | *[isi]* |

---

## 3.2 Pertanyaan Analisis Praktikum Minggu 7 (Level C1 – C6)

### 1. [C1 – Mengingat] Fungsi `/.well-known/core` (RFC 6690) dan Mekanisme CoAP `Observe` (RFC 7641)
- **`/.well-known/core`:** Resource penemuan standar (*Resource Discovery*) berformat *CoRE Link Format* yang memungkinkan klien CoAP menanyakan daftar seluruh endpoint, tipe resource (`rt`), antarmuka (`if`), format konten (`ct=50` untuk JSON), dan dukungan observasi (`obs`) tanpa *hardcoding* URL.
- **CoAP `Observe` (Option `Observe=0`):** Mengubah pola *request-response* menjadi *publish-subscribe* ringan di atas UDP; server (`TempSensorResource`) secara otomatis mendorong pembaruan ke klien setiap kali `updated_state()` dipanggil tanpa klien perlu melakukan *polling* GET berkala.

### 2. [C2 – Memahami] Perbedaan `CoAP CON`, `CoAP NON`, `MQTT QoS 1`, dan `HTTP/REST`
- **`CoAP CON` (Confirmable):** Menggunakan UDP dengan ACK + *exponential backoff retransmission* pada lapisan aplikasi CoAP. Andal tanpa overhead *3-way handshake* TCP.
- **`CoAP NON` (Non-Confirmable):** Mengirim pesan UDP tanpa ACK dan tanpa retransmisi; latensi minimum untuk data sukses, tetapi *Delivery Ratio* turun sebanding dengan tingkat *packet loss*.
- **`MQTT QoS 1` & `HTTP_POST`:** Berjalan di atas TCP; pada jaringan dengan *packet loss* tinggi (Skenario C: 15% loss, 250ms delay), mekanisme retransmisi TCP dan *congestion control* menyebabkan **P95 RTT** melonjak tajam (*tail latency*) dibanding UDP CoAP.

### 3. [C3 – Menerapkan] Interpretasi Statistik Grafik P50 vs P95 RTT & Delivery Ratio
Skrip `plot_benchmark.py` memvisualisasikan perbandingan **P50** (median), **P95** (persentil ke-95), dan **Delivery Ratio (%)** untuk ketiga skenario:
- **Mengapa P50 dan P95 wajib dipisahkan (tidak cukup rata-rata)?** Pada Skenario B dan C (*loss* 5%–15%), sebagian besar paket tiba mendekati nilai delay dasar (tercermin pada **P50**), namun paket yang mengalami *packet drop* memicu retransmisi eksponensial sehingga menghasilkan lonjakan ekstrem pada **P95 (*tail latency*)**. Rata-rata aritmetika (*mean*) rentan menyembunyikan lonjakan ekor atau terdistorsi oleh *outlier*, sedangkan P50 + P95 memberikan gambaran realistis bagi SLA sistem *real-time* IoT.
- **Hubungan dengan Delivery Ratio:** `CoAP_NON` menunjukkan penurunan *Delivery Ratio* paling terlihat pada Skenario C karena tidak melakukan retransmisi, sedangkan `CoAP_CON`, `MQTT_QoS1`, dan `HTTP_POST` mempertahankan *Delivery Ratio* tinggi dengan biaya peningkatan P95 RTT.

### 4. [C4 – Menganalisis] Cara Kerja `tc netem` dan Pentingnya Reset `tc qdisc`
Utilitas Linux `tc` (*Traffic Control*) dengan *queuing discipline* `netem` (*Network Emulator*) mencegat paket keluar pada antarmuka `eth0` kontainer `benchmark-runner` dan menyuntikkan delay terdistribusi normal (`100ms ± 20ms` / `250ms ± 50ms`) serta probabilitas *packet drop* (`5%` / `15%`).
Aturan `tc` bersifat persisten selama antarmuka aktif; oleh karena itu `netem_benchmark.py` mengeksekusi `tc qdisc del dev eth0 root` di dalam blok `finally:` agar kondisi jaringan kembali bersih setelah eksperimen berakhir dan tidak merusak pengukuran berikutnya.

### 5. [C5 – Mengevaluasi] Pemilihan Protokol Terbaik Berdasarkan Karakteristik Jaringan IoT
- **Jaringan Lapangan Terbatas / Seluler Lossy (Skenario C):** **CoAP CON** unggul untuk pengiriman event/aktuator (`PUT /actuator/siren`) karena ringan di UDP tanpa jabat tangan TCP berulang namun tetap memiliki retransmisi terkontrol; **CoAP NON** cocok untuk telemetri berfrekuensi tinggi yang toleran kehilangan sampel sesekali.
- **Broker Terpusat & Fan-out Banyak Subscriber:** **MQTT** unggul ketika arsitektur membutuhkan topik hierarkis dan *Persistent Session*.
- **Integrasi Web/API Eksternal di Jaringan Stabil (Skenario A):** **HTTP/REST** paling mudah diintegrasikan dengan ekosistem web standar.

### 6. [C6 – Mencipta] Resource Baru `/sensor/battery` Terdaftar di `/.well-known/core`
Pada `coap_server/coap_server.py`, ditambahkan kelas `BatteryResource(resource.ObservableResource)` dan didaftarkan pada `Site`:
```python
battery_res = BatteryResource()
root.add_resource(("sensor", "battery"), battery_res)
```
Dengan `get_link_description()` (`rt="sensor.battery"`, `if="sensor"`, `ct="50"`, `obs`), permintaan `GET /.well-known/core` secara otomatis mengembalikan entri:
```text
</sensor/battery>;rt="sensor.battery";if="sensor";ct="50";obs
```
Resource ini menyediakan status tegangan baterai (`battery_v`), persentase (`battery_pct`), dan ambang status (`NORMAL` / `LOW` saat `< 25%`), serta mendukung mode `Observe`.

---

## 3.3 Ceklis Verifikasi Laboratorium (Paraf Asisten) & Status Penilaian

| No | Unjuk Kerja yang Diverifikasi Asisten Laboratorium | Status | Paraf Asisten |
|:--:|:---|:---:|:---:|
| **1** | Empat kontainer Lab-5 aktif; uji `/.well-known/core`, `PUT /actuator/siren`, dan **Observe** berjalan tanpa galat. | ☐ Lulus | ____________ |
| **2** | Eksperimen `tc netem` (Skenario A, B, C) berhasil dijalankan, data tersimpan ke CSV, dan aturan `tc` telah di-reset. | ☐ Lulus | ____________ |
| **3** | Grafik P50/P95 RTT & Delivery Ratio (C3) tersaji lengkap dan interpretasi perbandingan protokol valid secara statistik. | ☐ Lulus | ____________ |
| **4** | Resource baru C6 (`/sensor/battery`) terdaftar di `/.well-known/core` dan kode + laporan telah di-*push* ke Git kelompok. | ☐ Lulus | ____________ |

> **Komposisi Nilai Lab-5 (Sesuai RPS Bagian 5.5):**  
> Validitas eksperimen Docker/`aiocoap`/`tc netem` & bukti log (**40%**) · Data CSV, grafik & analisis C1–C6 (**30%**) · Kualitas kode & Git (**20%**) · Format laporan & ketepatan waktu (**10%**).
