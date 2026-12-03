# LAPORAN PRAKTIKUM TEKNOLOGI INTERNET OF THINGS (IoT)
## MODUL LAB-4 (MINGGU 6): MOSQUITTO BROKER, ESP32 PUB/SUB, QoS & LWT

**Program Studi:** S1 Informatika, Fakultas Teknik, Universitas Bengkulu  
**Laboratorium:** Jaringan Komputer & Sistem Tertanam FT UNIB  
**Modul:** Lab-4 — Mosquitto Broker, ESP32 Pub/Sub, QoS & LWT (Bobot 2% NA)  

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

### Tabel 3.1 — Perbandingan Transaksi QoS 0, QoS 1, dan QoS 2 (Log Mosquitto & `qos_persistent_demo.py`)

> *Catatan: Isi kolom **Waktu Rata-rata (ms)** dan **Cuplikan Log Paket Mosquitto** setelah menjalankan `qos_persistent_demo.py --mode qos` bersama `docker compose logs -f mosquitto`.*

| Level QoS | Jaminan Pengiriman | Paket Kontrol Protokol | Waktu Rata-rata (ms/pesan) | Cuplikan Log Mosquitto |
|:---:|:---|:---|:---:|:---|
| **QoS 0** | *At most once* (maks. 1×) | `PUBLISH` saja | *[isi hasil ukur]* | *[isi log]* |
| **QoS 1** | *At least once* (min. 1×) | `PUBLISH` → `PUBACK` | *[isi hasil ukur]* | *[isi log]* |
| **QoS 2** | *Exactly once* (tepat 1×) | `PUBLISH` → `PUBREC` → `PUBREL` → `PUBCOMP` | *[isi hasil ukur]* | *[isi log]* |

### Tabel 3.2 — Pembuktian *Persistent Session* & LWT (`--crash-after`)

| Skenario Uji | Parameter Uji | Hasil Pengamatan | Waktu Pemicu / Status |
|:---|:---|:---|:---|
| *Persistent Session* (`clean_session=False`) | `client_id=esp32_irigasi_persistent_01`, QoS 1, 3 pesan saat offline | *[isi: 3/3 pesan diterima saat reconnect]* | *[isi log broker]* |
| LWT `--crash-after` | $T_{\text{KA}} = 10\text{ s}$, `--crash-after 6` | Payload `"offline"` dengan `retain=True` muncul otomatis | *Estimasi $\approx 15\text{ s}$ / Terukur: [isi]* |

---

## 3.2 Pertanyaan Analisis Praktikum Minggu 6 (Level C1 – C6)

### 1. [C1 – Mengingat] Perbedaan Wildcard `+` dan `#` pada Hierarki Topik MQTT
- **Wildcard `+` (*Single-Level*):** Menggantikan tepat satu tingkat hierarki topik di posisi tersebut. Contoh: `unib/iot/irigasi/+/suhu` cocok dengan `unib/iot/irigasi/zona1/suhu` dan `unib/iot/irigasi/zona2/suhu`, tetapi tidak cocok dengan `unib/iot/irigasi/zona1/kelembaban` maupun `unib/iot/irigasi/zona1/sub/suhu`.
- **Wildcard `#` (*Multi-Level*):** Harus ditempatkan pada level paling akhir dan mencocokkan nol atau lebih sub-level di bawahnya. Contoh: `unib/iot/irigasi/#` menangkap seluruh topik telemetri, perintah, dan status di bawah `irigasi/`.

### 2. [C2 – Memahami] Mekanisme *Handshaking* QoS 0, QoS 1, dan QoS 2
- **QoS 0 (*Fire-and-Forget*):** Pengirim mengirim `PUBLISH` sekali tanpa menunggu balasan maupun menyimpan pesan ulang. Paling cepat dan hemat bandwidth, tetapi pesan dapat hilang jika TCP terputus.
- **QoS 1 (*Acknowledged Delivery*):** Pengirim menyimpan pesan hingga menerima `PUBACK` dari broker/penerima. Menjamin pesan sampai minimal sekali, namun berisiko duplikasi bila `PUBACK` hilang di jalan.
- **QoS 2 (*Four-Way Handshake*):** Menggunakan pertukaran `PUBLISH` → `PUBREC` → `PUBREL` → `PUBCOMP` agar pesan dijamin diterima tepat satu kali tanpa duplikasi, dengan konsekuensi latensi paling tinggi (4 kali lipat lalu lintas paket kontrol dibanding QoS 0).

### 3. [C3 – Menerapkan] Peran *Persistent Session* (`clean_session=False`) dan *Retained Message*
- **Persistent Session:** Saat klien terhubung dengan `clean_session=False` (atau `clean_start=False`) dan `client_id` yang tetap, broker Mosquitto menyimpan daftar langganan (*subscription*) dan menampung pesan QoS 1/2 yang masuk selama klien terputus (`persistence true` pada `mosquitto.conf`). Begitu klien kembali terhubung dengan `client_id` yang sama, broker langsung mengirim seluruh pesan tertunda.
- **Retained Message:** Broker menyimpan 1 pesan terakhir yang ditandai `retain=True` pada suatu topik (misal `unib/iot/irigasi/esp32_01/status` atau `led/state`) sehingga subscriber baru yang baru bergabung langsung menerima status terakhir tanpa menunggu siklus publish berikutnya.

### 4. [C4 – Menganalisis] Mekanisme Pemicuan *Last Will and Testament* (LWT) pada $\approx 1,5 \times T_{\text{KA}}$
Dalam protokol MQTT, jika klien terhubung dengan parameter *Keep-Alive* sebesar $T_{\text{KA}}$ detik (pada eksperimen ini $T_{\text{KA}} = 10\text{ s}$), klien wajib mengirim paket kontrol (seperti `PUBLISH` atau `PINGREQ`) sebelum periode $T_{\text{KA}}$ berakhir. Apabila klien mengalami *crash* atau mati listrik mendadak tanpa sempat mengirim paket `DISCONNECT` yang bersih (disimulasikan oleh `lwt_crash_simulator.py --crash-after 6`), spesifikasi MQTT menetapkan broker menunggu masa tenggang **1,5 kali Keep-Alive** ($1,5 \times 10\text{ s} = 15\text{ detik}$). Setelah $1,5 \times T_{\text{KA}}$ terlewati tanpa aktivitas klien, broker menganggap klien mati dan segera menerbitkan pesan LWT `"offline"` berstatus `RETAINED` ke seluruh pemantau.

### 5. [C5 – Mengevaluasi] Pemilihan Level QoS yang Tepat pada Sistem Irigasi ESP32
- **Telemetri Periodik Sensor (`.../telemetry`):** Lebih ideal memakai **QoS 0** atau **QoS 1** karena data sensor dikirim berkala tiap 3 detik; kehilangan 1 sampel periodik akan langsung tergantikan pada siklus berikutnya, sehingga QoS 2 hanya memboroskan memori RAM ESP32 dan waktu CPU.
- **Perintah Aktuator & LWT Status (`.../led/cmd`, `.../status`):** Wajib minimal **QoS 1** agar perintah menyalakan/mematikan pompa dari MQTT Explorer maupun status `online`/`offline` tidak hilang diam-diam saat kualitas sinyal Wi-Fi menurun.

### 6. [C6 – Mencipta] Modifikasi C6 pada Firmware ESP32 Irigasi (`esp32_mqtt_irrigation`)
Modifikasi C6 yang diterapkan pada `esp32_mqtt_irrigation/src/main.cpp` meliputi:
1. **Max-Run Safety Watchdog (`WATCHDOG_MAX_RUN_MS = 25000 ms`):** Saat operator menyalakan LED Irigasi (`GPIO 4`) melalui MQTT Explorer (baik `ON` maupun JSON `{"led":"ON","duration_s":15}`), timer pengaman berjalan. Jika melewati batas durasi tanpa perintah `OFF`, ESP32 otomatis memutus LED Irigasi, menyalakan LED Merah Alert (`GPIO 18`), dan mengirim pesan retained ke `unib/iot/irigasi/esp32_01/alert` (mencegah genangan banjir jika koneksi broker/operator terputus).
2. **Mode Ganda `AUTO` (Histeresis) / `MANUAL`:** Dapat dialihkan melalui topik `unib/iot/irigasi/esp32_01/mode/cmd` maupun tombol fisik `GPIO 26`, lengkap dengan sinkronisasi status `RETAINED` ke topik `unib/iot/irigasi/esp32_01/led/state`.

---

## 3.3 Ceklis Verifikasi Laboratorium & Komponen Penilaian Laporan Lab-4 (Bobot 2% NA)

| No | Unjuk Kerja yang Diverifikasi Asisten Laboratorium | Status | Paraf Asisten |
|:--:|:---|:---:|:---:|
| **1** | Broker Mosquitto Docker aktif dan mahasiswa berhasil membuktikan pencocokan wildcard `+` dan `#` pada MQTT Explorer/CLI. | ☐ Lulus | ____________ |
| **2** | Log transaksi QoS `0/1/2` dan pembuktian *Persistent Session* terekam lengkap sesuai Tabel 3.1–3.2. | ☐ Lulus | ____________ |
| **3** | Eksperimen `--crash-after` berhasil memicu LWT `offline` berstatus `RETAINED` tepat setelah $\approx 1,5 \times T_{\text{KA}}$. | ☐ Lulus | ____________ |
| **4** | Kendali LED irigasi ESP32 Wokwi dari MQTT Explorer + modifikasi C6 berfungsi dan telah di-*push* ke Git kelompok. | ☐ Lulus | ____________ |

> **Komposisi Nilai Lab-4 (Sesuai RPS Bagian 5.5):**  
> Fungsionalitas & bukti uji (**40%**) · Analisis data Tabel 3.1–3.2 & jawaban C1–C6 (**30%**) · Kualitas desain topik & kode/Git (**20%**) · Format laporan & ketepatan waktu (**10%**).
