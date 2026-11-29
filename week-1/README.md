# Perancangan Sistem Smart Lamp Berbasis ESP32 Menggunakan Sensor Suara
**Program Studi S1 Informatika, Fakultas Teknik, Universitas Bengkulu**  
**Mata Kuliah:** Teknologi IoT | Praktikum Minggu 1 (Lab-0: Toolchain & Wokwi Simulator)

> 🔗 **Tautan Simulasi Wokwi:** [https://wokwi.com/projects/480138974654676993](https://wokwi.com/projects/480138974654676993)

---

## 1. Deskripsi Proyek
Proyek ini merancang sistem lampu pintar (**Smart Lamp**) yang dikendalikan dengan **tepukan tangan dua kali (double clap)** menggunakan **ESP32** dan sensor suara **KY-038**, dilengkapi indikator LED serta tombol manual/darurat dan simulasi CLAP.

---

## 2. Anggota Kelompok
| No | Nama Lengkap | NIM | Peran Utama |
|:---:|---|:---:|---|
| 1 | **Dwi Juliani** | G1A024084 | Setup PlatformIO, Toolchain & Dependencies |
| 2 | **Adiva Luthfiyyah Yulian** | G1A024110 | Firmware Logic (Non-blocking, Double Clap & C6) |
| 3 | **Agief Vemas A** | G1A024037 | Wiring Diagram Wokwi, Telemetri JSON & Testing |

---

## 3. Struktur 5 Folder Standar Repositori
Repositori ini disusun mengikuti arsitektur proyek PlatformIO / IoT Lab standar:
```text
IOT-A2D/
├── src/                  # Folder 1: Berkas sumber utama (main.cpp)
├── include/              # Folder 2: File header konfigurasi hardware (config.h)
├── lib/                  # Folder 3: Modul / pustaka lokal
├── docs/                 # Folder 4: Laporan, evaluasi C5, dokumentasi blocking vs non-blocking
├── diagram/              # Folder 5: Skematik rangkaian Wokwi (diagram.json)
├── platformio.ini        # File konfigurasi PlatformIO Build System
├── diagram.json          # File rangkaian Wokwi Simulator
├── wokwi.toml            # File integrasi Wokwi di VS Code
└── README.md             # Dokumentasi utama proyek
```

---

## 4. Wiring Hardware & Komponen

| Komponen | Pin Komponen | Pin ESP32 DevKit | Fungsi |
|---|---|---|---|
| **Sensor Suara KY-038** | VCC | 3V3 | Catu daya |
| | GND | GND | Ground |
| | DO | GPIO 27 | Deteksi tepukan suara |
| | AO | GPIO 34 | Level kebisingan analog |
| **LED Lampu Utama** | Anoda (via R 220 Ω) | GPIO 26 | Lampu pintar (Kuning) |
| | Katoda | GND | Ground |
| **LED Status Tepukan** | Anoda (via R 220 Ω) | GPIO 25 | Indikator tepukan suara (Hijau) |
| | Katoda | GND | Ground |
| **Pushbutton Biru** | Kaki 1 / 2 | GPIO 14 / GND | Saklar manual & Mode Cepat (C6) |
| **Pushbutton Merah** | Kaki 1 / 2 | GPIO 13 / GND | Simulasi tepukan tangan (CLAP) di Wokwi |

---

## 5. Cara Kerja Sistem
1. **Deteksi Double Clap:**
   - Ketika tepukan pertama terdeteksi, LED hijau berkedip singkat dan mikrokontroler membuka jendela waktu 1 detik.
   - Jika tepukan kedua terjadi dalam rentang waktu < 1 detik, status lampu utama (LED kuning) di-*toggle* (ON $\leftrightarrow$ OFF).
2. **Telemetri JSON Valid (ArduinoJson):**
   - ESP32 secara periodik mengirimkan data telemetri berformat JSON ke Serial Monitor yang mencakup status lampu, level suara, mode, mode eksekusi (`BLOCKING` / `NON-BLOCKING`), interval, dan `uptime_ms`.
3. **[C6 - Mencipta] Kontrol Interval Mode Darurat:**
   - Mode Normal: Telemetri dikirim setiap **2000 ms**.
   - Mode Cepat/Darurat: Ketika tombol biru ditekan, interval otomatis berubah menjadi **500 ms** (dan lampu di-*toggle* secara manual).
   - Menekan tombol sekali lagi mengembalikan interval ke **2000 ms**.
4. **Demonstrasi Blocking vs Non-Blocking (`delay()` vs `millis()`):**
   - Secara default, sistem berjalan pada mode **Non-Blocking (`millis()`)** sehingga deteksi tepukan suara dan tombol manual tetap responsif setiap saat.
   - Untuk keperluan demonstrasi Ceklis 3, mode eksekusi dapat diganti langsung melalui **Serial Monitor**: ketik **`B`** (atau `blocking`) untuk menguji mode *blocking* (`delay()`), dan ketik **`N`** (atau `nonblocking`) untuk kembali ke mode *non-blocking*.

---

## 6. Panduan Menjalankan Simulasi di Wokwi
1. Buka tautan simulasi: 👉 [Wokwi Project 480138974654676993](https://wokwi.com/projects/480138974654676993).
2. Salin isi file `src/main.cpp` (sebagai `sketch.ino`) dan `diagram.json` ke proyek Wokwi, atau jalankan lewat ekstensi Wokwi di VS Code setelah *build* PlatformIO.
3. Klik tombol **Start Simulation**.
4. Buka tab **Serial Monitor** (115200 baud).
5. Klik tombol merah **CLAP** 2 kali berturut-turut untuk menyalakan/mematikan lampu.
6. Klik tombol biru **Manual / Mode** untuk menyalakan lampu manual dan mengubah interval pengiriman telemetri dari 2000 ms ke 500 ms.
7. *(Demo Ceklis 3)* Ketik **`B`** di Serial Monitor untuk menguji mode **Blocking** (tombol macet/terlewat saat jeda `delay()`), lalu ketik **`N`** untuk kembali ke mode **Non-Blocking** (tombol langsung responsif).

---

## 7. Pemenuhan Ceklis Verifikasi Laboratorium (Tabel 3.3)
1. **Toolchain PlatformIO:** `platformio.ini` terkonfigurasi dengan pustaka `ArduinoJson` (`firmware.bin zero error`).
2. **ESP32 + Sensor Suara KY-038 + LED + Pushbutton:** Terintegrasi di simulasi Wokwi dengan output JSON valid.
3. **Demonstrasi Blocking vs Non-Blocking:** Terdokumentasi lengkap di [`docs/laporan_praktikum_minggu_1.md`](docs/laporan_praktikum_minggu_1.md).
4. **Struktur 5 Folder & Riwayat Commit Tim:** Repositori memiliki 5 folder standar dengan commit dari seluruh anggota tim (Dwi Juliani, Adiva Luthfiyyah Yulian, Agief Vemas A).
