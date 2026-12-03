# CEKLIS VERIFIKASI LABORATORIUM — PRAKTIKUM MINGGU 4

**Mata Kuliah** : Teknologi Internet of Things (IoT)  
**Modul**       : Formatif M4 — Edge Gateway, Serial Ingestion, Docker, & Serialisasi Data  
**Sub-CPMK**    : Sub-CPMK 2.2 & 7.1  
**Durasi**      : 1 × 170 Menit  

---

## 3.3 Ceklis Verifikasi Laboratorium (Paraf Asisten) & Status Penilaian

| No | Unjuk Kerja yang Diverifikasi Asisten Laboratorium | Status | Paraf Asisten |
|:--:|:---|:---:|:---:|
| **1** | Aliran data serial ESP32 / `simulated_sender.py` berhasil dibaca stabil oleh parser Python tanpa galat *framing*. | ☐ Lulus | ____________ |
| **2** | Kompilasi `telemetry.proto` berhasil dan hasil benchmark JSON vs CBOR vs Protobuf terekam lengkap pada Tabel 3.1. | ☐ Lulus | ____________ |
| **3** | Stack Docker Compose (`gateway-bridge` + `local-broker`) berjalan stabil dan lolos uji pemulihan koneksi Tabel 3.2. | ☐ Lulus | ____________ |
| **4** | Rancangan C6 (*SQLite Store-and-Forward*) terdokumentasi dan diselaraskan dengan Proposal Proyek Milestone 1 (M1). | ☐ Lulus | ____________ |

> **Status Evaluasi (Sesuai RPS Minggu 4):**  
> Praktikum Minggu 4 bersifat **formatif** sebagai pembekalan teknis lapisan *edge* (penilaian sumatif Minggu 4 difokuskan pada **Pitching Proposal Milestone 1 — 5% NA** dan **LK-2 — 1% NA**).

---

## 🎯 Panduan Demonstrasi ke Asisten Laboratorium

1. **Item 1 — Serial Ingestion Stabil Tanpa Galat Framing:**
   - Jalankan `simulated_sender.py --corrupt-first` dan `gateway_service.py`.
   - Tunjukkan kepada asisten bahwa potongan frame JSON pertama yang rusak tertangani oleh `JSONDecodeError` (dibuang aman tanpa crash), lalu paket berikutnya terbaca stabil setiap 2 detik.
2. **Item 2 — Kompilasi Protobuf & Benchmark Tabel 3.1:**
   - Tunjukkan file `telemetry.proto` dan hasil kompilasi `telemetry_pb2.py` via `protoc --python_out=. telemetry.proto`.
   - Jalankan `benchmark_serialization.py` dan tunjukkan hasil ukuran byte & waktu pengkodean ($\mu\text{s}$) di Tabel 3.1.
3. **Item 3 — Docker Compose & Uji Pemulihan Koneksi (Tabel 3.2):**
   - Jalankan `docker compose ps` untuk memperlihatkan kedua kontainer (`gateway-bridge` dan `local-broker`) berstatus `Up`.
   - Putus sumber serial (`simulated_sender.py` / kabel USB) selama 10 detik lalu sambungkan kembali; tunjukkan di `docker compose logs -f gateway-bridge` bahwa kontainer melakukan *auto-reconnect* tanpa mengalami *crash-loop*.
4. **Item 4 — Rancangan C6 (*SQLite Store-and-Forward*) & Sinkronisasi M1:**
   - Tunjukkan implementasi `offline_store_forward.py` (`pending_telemetry` dengan kolom `id`, `payload_proto`, `created_at`) serta hasil uji unit `test_offline_store_forward.py`.
   - Jelaskan keselarasan rancangan *buffer* lokal ini dengan arsitektur keandalan jaringan pada Proposal Milestone 1 kelompok.
