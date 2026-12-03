# LAPORAN PRAKTIKUM TEKNOLOGI INTERNET OF THINGS (IoT)
## MODUL FORMATIF M4: EDGE GATEWAY, SERIAL INGESTION, DOCKER, & SERIALISASI DATA

**Program Studi:** S1 Informatika, Fakultas Teknik, Universitas Bengkulu  
**Laboratorium:** Jaringan Komputer & Sistem Tertanam FT UNIB  
**Kode Lab:** Formatif (M4) — Persiapan Milestone 1  
**Sub-CPMK:** Sub-CPMK 2.2 & 7.1  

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

### Tabel 3.1 — Hasil Benchmark Kuantitatif Serialisasi Data IoT ($N = 10.000$ Iterasi)

> *Catatan: Isi kolom **Ukuran (Byte)**, **Encode ($\mu\text{s}$)**, dan **Reduksi vs JSON** setelah menjalankan `protoc --python_out=. telemetry.proto` dan `python3 benchmark_serialization.py` di lingkungan praktikum Anda.*

| No | Format Serialisasi | Ukuran (Byte) | Encode ($\mu\text{s}$) | Reduksi vs JSON | Kebutuhan Skema Eksternal |
|:--:|:---|:---:|:---:|:---:|:---|
| 1 | JSON (RFC 8259) | *143 B (default) / [hasil ukur]* | *[hasil ukur]* | `0,0%` (Baseline) | Tidak (*Self-describing*) |
| 2 | CBOR (RFC 8949) | *[hasil ukur]* | *[hasil ukur]* | *[hasil ukur]* | Tidak (*Self-describing*) |
| 3 | Protocol Buffers v3 | *[hasil ukur]* | *[hasil ukur]* | *[hasil ukur]* | Ya (`.proto` dikompilasi) |

### Tabel 3.2 — Observasi Eksekusi Kontainer Docker Compose & Ketahanan Koneksi

| Skenario Pengujian | Status Kontainer (`docker compose ps`) | Catatan Log `docker compose logs` |
|:---|:---|:---|
| Startup awal (`gateway-bridge` + `local-broker`) | *[isi: Up / Up]* | *[isi cuplikan log koneksi serial & MQTT terhubung]* |
| Sumber serial/USB diputus paksa 10 detik | *[isi: Up (tetap berjalan)]* | *[isi cuplikan log retry loop serial tanpa container restart]* |
| Sumber serial/USB disambungkan kembali | *[isi: Up (pulih otomatis)]* | *[isi cuplikan log auto-reconnect & pembacaan data lanjut]* |

---

## 3.2 Pertanyaan Analisis Praktikum Minggu 4 (Level C1 – C6)

### 1. [C1 – Mengingat] Fungsi `/dev/ttyUSB0` dan Grup `dialout` pada Linux
**Pertanyaan:** Apa fungsi berkas perangkat `/dev/ttyUSB0` pada sistem operasi Linux, dan mengapa pengguna non-root wajib bergabung dalam grup `dialout` untuk mengaksesnya?

**Jawaban:**
- **Fungsi `/dev/ttyUSB0`:** Pada arsitektur Linux (*everything is a file*), `/dev/ttyUSB0` adalah *character device file* yang merepresentasikan antarmuka port serial UART berbasis adaptor USB-to-Serial (seperti CP2102 atau CH340 pada papan ESP32 DevKitC). Melalui berkas perangkat ini, aplikasi di *user-space* (seperti `pyserial`) dapat melakukan operasi baca (`read`) dan tulis (`write`) aliran byte serial secara langsung terhadap *driver* kernel `usbserial`.
- **Alasan Grup `dialout`:** Demi prinsip *least privilege* dan keamanan sistem, kernel/udev menetapkan kepemilikan berkas perangkat serial kepada `root:dialout` dengan izin akses baca/tulis hanya untuk pemilik dan grup (`crw-rw----`). Pengguna non-root tidak diberikan akses default agar proses sembarang tidak dapat menyadap atau mengirim perintah ke perangkat keras serial. Dengan menjalankan `sudo usermod -aG dialout $USER` (diikuti *logout/login* ulang), pengguna memperoleh izin akses langsung ke `/dev/ttyUSB0` tanpa perlu menjalankan skrip Python menggunakan `sudo` yang berisiko tinggi.

---

### 2. [C2 – Memahami] Perbandingan Ukuran Muatan CBOR vs JSON vs Protobuf
**Pertanyaan:** Berdasarkan Tabel 3.1, jelaskan mengapa ukuran muatan CBOR lebih kecil daripada JSON, tetapi masih lebih besar daripada Protobuf! Komponen metadata apa yang masih dibawa oleh CBOR?

**Jawaban:**
- **Mengapa CBOR lebih kecil dari JSON:** JSON adalah format berbasis teks ASCII/UTF-8 yang menyertakan tanda kutip (`"`), titik dua (`:`), koma (`,`), kurung kurawal (`{}`), spasi pemisah, serta merepresentasikan angka dalam karakter ASCII (misalnya `1794212500` memakan 10 byte teks). Sebaliknya, CBOR (RFC 8949) menyandikan tipe data secara biner ringkas (*major type + additional information*), sehingga bilangan bulat, *float*, dan panjang string dikemas dalam format biner padat tanpa karakter pembatas teks.
- **Mengapa CBOR masih lebih besar dari Protobuf:** CBOR bersifat *self-describing* (tanpa skema eksternal), sedangkan Protocol Buffers menggunakan kontrak skema `.proto` yang telah dikompilasi.
- **Komponen metadata yang masih dibawa CBOR:** Karena tidak memakai skema eksternal, CBOR tetap harus membawa **nama/kunci field string** secara penuh di setiap paket (seperti `"node_id"`, `"timestamp"`, `"temp"`, `"hum"`, `"battery"`, `"status"`) beserta **tag tipe mayor & panjang data** untuk setiap kunci dan nilai dalam struktur *map*. Sebaliknya, Protobuf mengganti seluruh nama field teks tersebut dengan **nomor tag numerik kecil** (`field_number` + `wire_type` dalam 1 byte *varint*, misalnya `1`, `2`, `3`), sehingga *overhead* metadata per paket jauh lebih minimal.

---

### 3. [C3 – Menerapkan] Arsip Biner CBOR Lokal pada `gateway_service.py`
**Pertanyaan:** Modifikasilah `gateway_service.py` agar setiap rekaman JSON yang masuk dari serial dikonversi menjadi CBOR dan diarsipkan ke berkas biner lokal `telemetry_archive.cbor`. Lampirkan potongan kode dan ukuran berkas hasil 20 rekaman!

**Jawaban:**
Implementasi fungsi pengarsipan CBOR pada `lab03_minggu_04_edge_gateway/gateway_service.py` menggunakan format *CBOR Sequence* (RFC 8742) dengan mode *append binary* (`"ab"`):

```python
def archive_to_cbor(record: dict, archive_path: str) -> int:
    """C3: Konversi rekaman JSON menjadi CBOR dan arsipkan ke berkas biner lokal."""
    parent = os.path.dirname(archive_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    cbor_bytes = cbor2.dumps(record)
    with open(archive_path, "ab") as f:
        f.write(cbor_bytes)
        f.flush()
    return len(cbor_bytes)
```

Fungsi tersebut dipanggil pada *loop* utama `run_gateway()` setiap kali satu baris JSON valid berhasil diparsing:
```python
cbor_size = archive_to_cbor(record, args.cbor_archive)
archive_count += 1
```

**Cara verifikasi ukuran 20 rekaman:**
1. Jalankan `gateway_service.py` hingga log menampilkan `(arsip=20)`.
2. Periksa ukuran berkas `telemetry_archive.cbor`:
   - Linux/macOS: `ls -lh telemetry_archive.cbor` atau `stat -c%s telemetry_archive.cbor`
   - Windows PowerShell: `(Get-Item telemetry_archive.cbor).Length`
3. **Hasil pengamatan ukuran berkas (20 rekaman):** `_______ Byte` *(isi setelah eksekusi lokal)*.

---

### 4. [C4 – Menerapkan / Menganalisis] Perhitungan Biaya Seluler JSON vs Protobuf
**Pertanyaan:** Armada 50 pos pantau banjir DAS Air Bengkulu mengirim data setiap 30 detik dengan tarif kuota seluler Rp 25 per Kilobyte. Hitung selisih biaya operasional bulanan (30 hari) dan tahunan antara penggunaan JSON (130 B) dan Protobuf (42 B)!

**Jawaban:**
1. **Frekuensi & Total Paket:**
   - Jumlah pos pantau = $50\text{ node}$
   - Interval kirim = setiap $30\text{ detik} \rightarrow 2\text{ paket/menit} = 120\text{ paket/jam} = 2.880\text{ paket/hari/node}$
   - Total paket per hari (50 node) = $50 \times 2.880 = 144.000\text{ paket/hari}$
   - Total paket bulanan (30 hari) = $144.000 \times 30 = 4.320.000\text{ paket/bulan}$
   - Total paket tahunan (365 hari) = $144.000 \times 365 = 52.560.000\text{ paket/tahun}$

2. **Selisih Ukuran Muatan per Paket:**
   $$\Delta \text{Ukuran} = 130\text{ B} - 42\text{ B} = 88\text{ B/paket}$$

3. **Perhitungan Biaya dengan Konvensi Biner ($1\text{ KB} = 1.024\text{ Byte}$):**
   - **Bulanan (30 hari):**
     - Volume JSON: $\frac{4.320.000 \times 130}{1.024} = 548.437{,}5\text{ KB} \rightarrow \text{Biaya} = 548.437{,}5 \times \text{Rp } 25 = \text{Rp } 13.710.937{,}50$
     - Volume Protobuf: $\frac{4.320.000 \times 42}{1.024} = 177.187{,}5\text{ KB} \rightarrow \text{Biaya} = 177.187{,}5 \times \text{Rp } 25 = \text{Rp } 4.429.687{,}50$
     - **Selisih Biaya Bulanan:** $\text{Rp } 13.710.937{,}50 - \text{Rp } 4.429.687{,}50 = \mathbf{\text{Rp } 9.281.250{,}00\text{ / bulan}}$
   - **Tahunan (365 hari):**
     - Volume JSON: $\frac{52.560.000 \times 130}{1.024} = 6.672.656{,}25\text{ KB} \rightarrow \text{Biaya} = \text{Rp } 166.816.406{,}25$
     - Volume Protobuf: $\frac{52.560.000 \times 42}{1.024} = 2.155.781{,}25\text{ KB} \rightarrow \text{Biaya} = \text{Rp } 53.894.531{,}25$
     - **Selisih Biaya Tahunan:** $\text{Rp } 166.816.406{,}25 - \text{Rp } 53.894.531{,}25 = \mathbf{\text{Rp } 112.921.875{,}00\text{ / tahun}}$

4. *(Pembanding Konvensi Desimal SI $1\text{ KB} = 1.000\text{ Byte}$ pada tarif operator seluler):*
   - Selisih Bulanan (30 hari): $\frac{4.320.000 \times 88}{1.000} \times \text{Rp } 25 = \mathbf{\text{Rp } 9.504.000{,}00\text{ / bulan}}$
   - Selisih Tahunan (365 hari): $\frac{52.560.000 \times 88}{1.000} \times \text{Rp } 25 = \mathbf{\text{Rp } 115.632.000{,}00\text{ / tahun}}$

*(Penghematan kuota mencapai $\approx 67{,}69\%$ hanya dari efisiensi serialisasi lapisan aplikasi, belum termasuk overhead header TCP/IP/MQTT).*

---

### 5. [C5 – Mengevaluasi] Evaluasi `retry loop` Python vs `restart: unless-stopped` Docker
**Pertanyaan:** Evaluasilah perilaku `gateway_service.py` dan kebijakan `restart: unless-stopped` pada Docker ketika kabel USB ESP32 dicabut paksa lalu ditancapkan kembali. Kapan pendekatan *retry loop* di dalam Python lebih unggul daripada mengandalkan *restart* kontainer Docker?

**Jawaban:**
- **Evaluasi Perilaku Saat Kabel USB Dicabut & Ditancapkan:**
  - Jika aplikasi Python tidak menangani `SerialException` dan langsung *crash*, kebijakan `restart: unless-stopped` akan menghidupkan ulang seluruh kontainer. Namun, jika kabel USB terputus selama 10 detik atau lebih, Docker menerapkan *exponential back-off* pada proses restart sehingga jeda pemulihan bisa makin lama dan status kontainer terus berosilasi (*CrashLoop* / *Restarting*). Selain itu, ketika perangkat USB dicabut-pasang di Linux, *device node* kadang bergeser atau memicu kondisi *state* koneksi MQTT dan buffer lokal terputus berulang kali.
  - Dengan adanya *retry loop* di dalam `gateway_service.py`, saat `SerialException` atau socket EOF terjadi, kontainer **tetap berada dalam status `Up`**, koneksi ke `local-broker` MQTT dan koneksi SQLite *store-and-forward* tetap terjaga, dan layanan hanya mencoba membuka kembali port serial setiap 2 detik hingga perangkat tersambung kembali.
- **Kapan *Retry Loop* Python Lebih Unggul dari Restart Kontainer Docker:**
  1. **Gangguan I/O Sementara (*Transient Fault*):** Kabel USB longgar, reset ESP32, atau jeda singkat pengirim serial; proses tetap hidup tanpa overhead *teardown/startup* proses OS dan interpreter Python.
  2. **Mempertahankan State In-Memory & Koneksi Lain:** Koneksi broker MQTT, antrean pengiriman ulang (*store-and-forward*), dan *metrics* tidak ikut terputus saat hanya sisi serial yang terganggu.
  3. **Menghindari Docker Restart Back-off & Kebersihan Log:** Pemulihan berlangsung deterministik (misal setiap 2 detik), tidak memicu penumpukan jeda *exponential backoff* Docker.
  4. **Sebaliknya**, `restart: unless-stopped` tetap penting sebagai *safety net* tingkat infrastruktur untuk kasus *fatal crash* tak terduga (OOM, *segfault* C-extension, atau *reboot* Raspberry Pi).

---

### 6. [C6 – Mencipta] Desain & Implementasi Offline Store-and-Forward Berbasis SQLite
**Pertanyaan:** Rancanglah fungsi Python *Offline Store-and-Forward* berbasis SQLite pada *edge gateway* yang menyimpan payload Protobuf ke tabel `pending_telemetry (id, payload_proto, created_at)` saat broker pusat terputus, lalu mengirimkannya secara FIFO dan menghapusnya setelah sukses terkirim saat jaringan pulih!

**Jawaban:**
Rancangan fungsi telah diimplementasikan secara modular di `lab03_minggu_04_edge_gateway/offline_store_forward.py` dan diintegrasikan langsung ke `gateway_service.py`:

1. **Skema Tabel SQLite (`WAL Mode`):**
   ```sql
   CREATE TABLE IF NOT EXISTS pending_telemetry (
       id INTEGER PRIMARY KEY AUTOINCREMENT,
       payload_proto BLOB NOT NULL,
       created_at TEXT NOT NULL
   );
   ```
   Mode *Write-Ahead Logging* (`PRAGMA journal_mode=WAL`) dipilih agar operasi tulis ke disk aman terhadap kehilangan daya mendadak (*power-loss resilience*) di *edge gateway* Raspberry Pi.

2. **Alur Kerja Penyimpanan & Pengiriman Ulang FIFO:**
   - **Saat Broker Offline / Publish Gagal:** `gateway_service.py` memanggil `enqueue_pending_telemetry(db_conn, proto_bytes)` untuk menyimpan muatan biner Protobuf dan stempel waktu UTC ISO-8601 ke tabel `pending_telemetry`.
   - **Saat Koneksi Broker Pulih:** Sebelum mengirim paket baru, `gateway_service.py` memeriksa `count_pending_telemetry(db_conn) > 0` dan memanggil `flush_pending_telemetry(db_conn, publish_fn)`.
   - **Jaminan FIFO & Atomisitas:** Query menggunakan `ORDER BY id ASC` sehingga data terlama (*First-In*) selalu dikirim lebih dulu (*First-Out*). Baris dihapus (`DELETE FROM pending_telemetry WHERE id = ?`) **hanya setelah** `publish_fn(payload_bytes)` mengembalikan `True`. Jika koneksi kembali putus di tengah proses *flush*, fungsi langsung berhenti (`break`) agar urutan waktu data tidak teracak.

3. **Sinkronisasi dengan Proposal Proyek Milestone 1 (M1):**
   Komponen `offline_store_forward.py` menjadi lapisan ketahanan data (*zero data-loss edge buffering*) pada arsitektur Milestone 1 kelompok A2D: jika konektivitas internet/seluler antara *Edge Gateway* (Raspberry Pi) dan broker pusat terputus sementara, rekaman telemetri sensor tetap aman tersimpan dalam bentuk biner Protobuf yang sangat hemat ruang penyimpanan hingga jaringan kembali stabil.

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
