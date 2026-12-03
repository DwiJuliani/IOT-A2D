# LAPORAN PRAKTIKUM TEKNOLOGI INTERNET OF THINGS (IoT)
## MODUL LAB-3 (MINGGU 5): HTTP/REST, WEBSOCKET FULL-DUPLEX, & WIRESHARK

**Program Studi:** S1 Informatika, Fakultas Teknik, Universitas Bengkulu  
**Laboratorium:** Jaringan Komputer & Sistem Tertanam FT UNIB  
**Modul:** Lab-3 — HTTP/REST, WebSocket Full-Duplex & Wireshark (Bobot 2% NA)  

---

### IDENTITAS KELOMPOK A2D

| No | Nama Mahasiswa | NIM |
|:---:|---|:---:|
| 1 | **Dwi Juliani** | `G1A024084` |
| 2 | **Adiva Luthfiyyah Yulian** | `G1A024110` |
| 3 | **Agief Vemas A** | `G1A024037` |
| 4 | **Muhammad Jaka** | `G1A023042` |

---

## 3.1 Tabel Pengamatan Eksperimen Laboratorium

### Tabel 3.1 — Hasil Inspeksi Paket Jaringan di Wireshark (`tcp.port == 8000`)

> *Catatan: Isi kolom **Frame No.**, **Ukuran Frame (Byte)**, dan **Ringkasan Info Wireshark** berdasarkan hasil capture Wireshark di lingkungan praktikum Anda.*

| No | Jenis Lalu Lintas / Protokol | Frame No. | Ukuran Frame (Byte) | Ringkasan Info / Header Wireshark |
|:--:|:---|:---:|:---:|:---|
| 1 | Handshake WebSocket (`HTTP 101`) | *[isi]* | *[isi]* | `HTTP/1.1 101 Switching Protocols (Upgrade: websocket)` |
| 2 | Ingest Telemetri (`HTTP POST` → `201`) | *[isi]* | *[isi]* | `POST /api/v1/telemetry HTTP/1.1` → `201 Created` |
| 3 | Validasi Gagal (`HTTP POST` → `422`) | *[isi]* | *[isi]* | `POST /api/v1/telemetry HTTP/1.1` → `422 Unprocessable Entity` |
| 4 | Dorong Perintah (`WebSocket Text Frame`) | *[isi]* | *[isi]* | `WebSocket Text [FIN] — [WS-PUSH] pump_control` |
| 5 | Konfirmasi Device (`WebSocket Text Frame`) | *[isi]* | *[isi]* | `WebSocket Text [FIN] — ACK pump_state` |

### Tabel 3.2 — Observasi Uji Fungsional REST, Full-Duplex Control, & Auto-Flood Guard (C6)

| Skenario Uji | Masukan / Aksi | Hasil yang Diharapkan | Status Observasi |
|:---|:---|:---|:---:|
| Uji REST Valid (Swagger UI) | JSON sesuai skema `TelemetryIn` | Kode status `201 Created`, `valid_201_count` bertambah | *[Lulus / Catatan]* |
| Uji REST Invalid (Swagger UI) | Nilai di luar rentang (mis. `temp=999`) | Kode status `422`, `rejected_422_count` bertambah | *[Lulus / Catatan]* |
| Kendali Pompa Dashboard Web | Klik tombol `POMPA ON` | Server kirim `[WS-PUSH]`, device balas `ACK` instan | *[Lulus / Catatan]* |
| Pemicu `Auto-Flood Guard` (C6) | `water_level >= 80.0 cm` | Pompa dipaksa `OFF`, tombol `ON` terkunci, `triggers` naik | *[Lulus / Catatan]* |

---

## 3.2 Pertanyaan Analisis Praktikum Minggu 5 (Level C1 – C6)

### 1. [C1 – Mengingat] Perbedaan Mekanisme Komunikasi HTTP/REST vs WebSocket
- **HTTP/REST** menggunakan pola *request-response* satu arah yang diprakarsai klien (*stateless*). Untuk mengetahui perubahan status terbaru dari server, klien harus melakukan *polling* berulang dengan mengirim header HTTP lengkap di setiap permintaan.
- **WebSocket (RFC 6455)** menyediakan saluran komunikasi **full-duplex** persisten di atas satu koneksi TCP yang diawali oleh *HTTP Upgrade Handshake* (`101 Switching Protocols`). Setelah terhubung, baik server maupun klien dapat mengirim pesan (*frame*) kapan saja secara *real-time* dengan *overhead* header minimal (2–14 byte per frame).

### 2. [C2 – Memahami] Mekanisme *Handshake* `HTTP 101 Switching Protocols`
Saat browser (`ws://host:8000/ws/dashboard`) atau ESP32 (`ws://host:8000/ws/device/ESP32_UNIB_01`) memulai koneksi WebSocket:
1. Klien mengirim HTTP `GET` dengan header `Upgrade: websocket`, `Connection: Upgrade`, dan `Sec-WebSocket-Key`.
2. Server FastAPI/Uvicorn memvalidasi kunci tersebut, menghitung `Sec-WebSocket-Accept`, dan membalas **`HTTP/1.1 101 Switching Protocols`**.
3. Mulai titik tersebut, protokol pada soket TCP yang sama beralih dari HTTP menjadi biner/teks *WebSocket framing* tanpa menutup soket.

### 3. [C3 – Menerapkan] Validasi Skema Pydantic (`201 Created` vs `422 Unprocessable Entity`)
Pada `server/main.py`, model `TelemetryIn` mendefinisikan batas fisis sensor:
- `temp` dibatasi `-20.0 <= temp <= 85.0`,
- `hum` dibatasi `0.0 <= hum <= 100.0`,
- `water_level` dibatasi `0.0 <= water_level <= 150.0`.
Jika payload memenuhi seluruh tipe dan batasan, endpoint `POST /api/v1/telemetry` mengembalikan `201 Created`. Jika ada nilai rusak atau di luar rentang fisis sensor, Pydantic secara otomatis menolak permintaan sebelum masuk ke logika bisnis dan mengembalikan `422 Unprocessable Entity`, sekaligus dicatat oleh *exception handler* ke counter `rejected_422_count`.

### 4. [C4 – Menganalisis] Efisiensi Overhead Jaringan: HTTP Polling vs WebSocket Text Frame
Berdasarkan inspeksi Wireshark pada Tabel 3.1:
- Pada **HTTP Polling**, setiap siklus permintaan membawa ratusan byte header HTTP (`Host`, `User-Agent`, `Accept`, `Content-Length`, dll.) dan respons header berulang meskipun tidak ada perubahan status pompa.
- Pada **WebSocket Text Frame**, setelah fase *handshake* `HTTP 101`, pengiriman `[WS-PUSH]` dan `ACK` hanya membungkus payload JSON dengan header *frame* WebSocket sebesar beberapa byte (plus 4-byte *masking key* untuk arah klien→server), sehingga latensi kendali aktuator turun drastis ke skala milidetik dan beban bandwidth jauh lebih rendah.

### 5. [C5 – Mengevaluasi] Keandalan Kendali Aktuator dengan Pola `[WS-PUSH] + ACK`
Mengandalkan pengiriman perintah satu arah (*fire-and-forget*) tidak menjamin aktuator fisik (relay pompa) benar-benar berubah status. Pada implementasi Lab-3:
1. Dashboard Web mengirim niat perintah `pump_control` ke server.
2. Server menerbitkan frame `[WS-PUSH]` dengan `cmd_id` unik ke node tujuan.
3. Node (ESP32 / simulator) mengubah pin `GPIO 4` terlebih dahulu lalu mengirim frame `ACK` berisi `cmd_id` dan `pump_state` aktual kembali ke server untuk diteruskan ke Dashboard Web.
Dengan mekanisme *closed-loop acknowledgement* ini, antarmuka pengguna hanya menampilkan konfirmasi eksekusi setelah perangkat mengonfirmasinya.

### 6. [C6 – Mencipta] Rancangan Fitur Tambahan `GET /api/v1/stats` & *Auto-Flood Guard*
1. **Endpoint `GET /api/v1/stats`:**
   Menyediakan agregasi telemetri dan observabilitas protokol secara terpusat (`valid_201_count`, `rejected_422_count`, `ws_push_count`, `ws_ack_count`, status `pump_state`, daftar node aktif, statistik `avg/min/max water_level`, serta status dan jumlah pemicu `flood_guard`).
2. **Mekanisme *Auto-Flood Guard* Berbasis Histeresis:**
   - **Ambang Bahaya (`FLOOD_THRESHOLD_HIGH = 80.0 cm`):** Saat telemetri masuk menunjukkan `water_level >= 80.0 cm`, server segera mengaktifkan `flood_guard_active = True`, menaikkan `flood_guard_triggers`, memaksa `pump_state = "OFF"`, mendorong frame `[WS-PUSH]` ber-alasan `WATER_LEVEL_CRITICAL` ke seluruh node, serta memblokir tombol `POMPA ON` di Dashboard Web agar pompa tidak terus mengisi air saat kondisi banjir.
   - **Ambang Pemulihan (`FLOOD_THRESHOLD_SAFE = 70.0 cm`):** Status pengaman hanya dilepas kembali jika ketinggian air turun di bawah `70.0 cm` (mencegah osilasi kunci di sekitar ambang batas).

---

## 3.3 Ceklis Verifikasi Laboratorium (Paraf Asisten) & Status Penilaian

| No | Unjuk Kerja yang Diverifikasi Asisten Laboratorium | Status | Paraf Asisten |
|:--:|:---|:---:|:---:|
| **1** | Server FastAPI berjalan stabil; uji Swagger UI mengembalikan kode `201` (valid) dan `422` (invalid Pydantic). | ☐ Lulus | ____________ |
| **2** | Tangkapan paket Wireshark memperlihatkan `HTTP 101`, `HTTP POST`, dan `WebSocket Text Frame` lengkap dengan data Tabel 3.1. | ☐ Lulus | ____________ |
| **3** | Kendali tombol pompa di Dashboard Web langsung memicu `[WS-PUSH] + ACK` secara instan tanpa polling ulang. | ☐ Lulus | ____________ |
| **4** | Fitur tambahan C6 (`GET /api/v1/stats` & *Auto-Flood Guard*) berfungsi dan telah di-*push* ke cabang Git kelompok. | ☐ Lulus | ____________ |

> **Komposisi Nilai Lab-3 (Sesuai RPS Bagian 5.5):**  
> Fungsionalitas & bukti uji (**40%**) · Analisis data Tabel 3.1–3.2 & jawaban C1–C6 (**30%**) · Kualitas kode & Git (**20%**) · Format laporan & ketepatan waktu (**10%**).
