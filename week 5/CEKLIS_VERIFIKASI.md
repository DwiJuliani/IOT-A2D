# CEKLIS VERIFIKASI LABORATORIUM — PRAKTIKUM MINGGU 5 (LAB-3)

**Mata Kuliah** : Teknologi Internet of Things (IoT)  
**Modul**       : Panduan Praktikum Minggu 5 — Lab-3: HTTP/REST, WebSocket Full-Duplex & Wireshark  
**Program Studi**: S1 Informatika, Fakultas Teknik, Universitas Bengkulu  
**Bobot Nilai** : 2% Nilai Akhir (NA)  

---

## 3.3 Ceklis Verifikasi Laboratorium & Komponen Penilaian Laporan Lab-3 (Bobot 2% NA)

| No | Unjuk Kerja yang Diverifikasi Asisten Laboratorium | Status | Paraf Asisten |
|:--:|:---|:---:|:---:|
| **1** | Server FastAPI berjalan stabil; uji Swagger UI mengembalikan kode `201` (valid) dan `422` (invalid Pydantic). | ☐ Lulus | ____________ |
| **2** | Tangkapan paket Wireshark memperlihatkan `HTTP 101`, `HTTP POST`, dan `WebSocket Text Frame` lengkap dengan data Tabel 3.1. | ☐ Lulus | ____________ |
| **3** | Kendali tombol pompa di Dashboard Web langsung memicu `[WS-PUSH] + ACK` secara instan tanpa polling ulang. | ☐ Lulus | ____________ |
| **4** | Fitur tambahan C6 (`GET /api/v1/stats` & *Auto-Flood Guard*) berfungsi dan telah di-*push* ke cabang Git kelompok. | ☐ Lulus | ____________ |

> **Komposisi Nilai Lab-3 (Sesuai RPS Bagian 5.5):**  
> Fungsionalitas & bukti uji (**40%**) · Analisis data Tabel 3.1–3.2 & jawaban C1–C6 (**30%**) · Kualitas kode & Git (**20%**) · Format laporan & ketepatan waktu (**10%**).

---

## 🎯 Panduan Demonstrasi ke Asisten Laboratorium

1. **Butir 1 — FastAPI & Validasi Pydantic di Swagger UI (`201` vs `422`):**
   - Buka `http://127.0.0.1:8000/docs` pada `POST /api/v1/telemetry`.
   - Kirim payload valid → tunjukkan respons **HTTP `201 Created`**.
   - Kirim payload di luar rentang (misal `temp: 200` atau `water_level: -5`) → tunjukkan respons **HTTP `422 Unprocessable Entity`**.
2. **Butir 2 — Tangkapan Paket Wireshark (`HTTP 101`, `HTTP POST`, `WebSocket Text Frame`):**
   - Terapkan filter `tcp.port == 8000 && (http || websocket)` di Wireshark.
   - Tunjukkan paket `GET /ws/dashboard` → `HTTP/1.1 101 Switching Protocols`, paket `POST /api/v1/telemetry`, dan paket `WebSocket Text Frame` berisi JSON telemetri / perintah pompa.
3. **Butir 3 — Kendali Pompa Instan `[WS-PUSH] + ACK` Tanpa Polling:**
   - Buka tab Network DevTools (`F12`) pada Dashboard `http://127.0.0.1:8000/` untuk membuktikan **tidak ada request HTTP polling berkala**.
   - Klik tombol **POMPA ON / OFF**, lalu tunjukkan log `[WS-PUSH]` dan `[ACK]` muncul seketika di Dashboard maupun terminal simulator/ESP32.
4. **Butir 4 — Fitur Tambahan C6 (`GET /api/v1/stats` & *Auto-Flood Guard*) + Bukti Git:**
   - Naikkan `water_level >= 80.0` cm (via simulator `--flood-after` atau Swagger UI).
   - Tunjukkan **Auto-Flood Guard** otomatis memutus pompa (`OFF`) via `[WS-PUSH]` dan mengunci tombol `POMPA ON`.
   - Buka `http://127.0.0.1:8000/api/v1/stats` untuk memperlihatkan seluruh metrik & counter `flood_guard.triggers` terbarui, lalu jalankan `git log --oneline` di terminal.
