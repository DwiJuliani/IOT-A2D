# Repositori Praktikum IoT — Kelompok A2D

**Program Studi:** S1 Informatika, Fakultas Teknik, Universitas Bengkulu  
**Laboratorium:** Jaringan Komputer & Sistem Tertanam FT UNIB

Repositori ini berisi rangkaian proyek praktikum Internet of Things (IoT) berbasis **ESP32** yang telah dipisahkan rapi per minggu agar mudah dibuka, dikompilasi, dan disimulasikan secara mandiri.

---

## 👥 Anggota Kelompok A2D

| No | Nama Mahasiswa | NIM |
|:---:|---|:---:|
| 1 | **Dwi Juliani** | `G1A024084` |
| 2 | **Adiva Luthfiyyah Yulian** | `G1A024110` |
| 3 | **Agief Vemas A** | `G1A024037` |
| 4 | **Muhammad Jaka** | `G1A023042` |

---

## 📂 Daftar Proyek Per Minggu

| Folder | Modul | Topik & Fitur Utama | Dokumentasi / Laporan |
|---|---|---|---|
| **[`week-1/`](./week-1/README.md)** | Minggu 1 (Lab-0) | **Smart Lamp ESP32** — Sensor suara KY-038 (*double clap* non-blocking `millis()`), indikator LED & tombol manual/CLAP, demo mode *blocking* vs *non-blocking* (`B`/`N`), telemetri JSON (`ArduinoJson`), mode interval cepat/normal (C6), & simulasi Wokwi. | [Laporan Minggu 1](./week-1/docs/laporan_praktikum_minggu_1.md) |
| **[`week-2/`](./week-2/README.md)** | Minggu 2 (Lab-1) | **Irigasi Cerdas ESP32** — GPIO, ADC (`GPIO 34`), filter *Moving Average*, *Inverse Mapping*, perbandingan *Chattering* vs *Histeresis*, PWM LEDC, *Dry-Run Safety Cut-Off* (C6), & simulasi Wokwi. | [Laporan Minggu 2](./week-2/LAPORAN_PRAKTIKUM_WEEK_2.md) · [Ceklis Verifikasi](./week-2/CEKLIS_VERIFIKASI.md) |
| **[`week-3/`](./week-3/README.md)** | Minggu 3 (Lab-2) | **Monitoring Lingkungan ESP32** — Bus I2C (`0x3C` OLED SSD1306 & `0x76` BMP280), arsitektur FreeRTOS (*Task* & *Queue*), *Deep Sleep* (Timer & EXT0 `GPIO 33`), dan memori persisten `RTC_DATA_ATTR`. | [Laporan & Panduan Minggu 3](./week-3/LAPORAN_DAN_PANDUAN.md) |

---

## 🗂️ Struktur Direktori

```text
IOT-A2D/
├── README.md
├── .gitignore
├── week-1/                  # Proyek Praktikum Minggu 1 (PlatformIO + Wokwi)
│   ├── src/main.cpp
│   ├── include/config.h
│   ├── diagram/
│   ├── docs/
│   ├── platformio.ini
│   ├── diagram.json
│   └── wokwi.toml
├── week-2/                  # Proyek Praktikum Minggu 2 (PlatformIO + Arduino IDE + Wokwi)
│   ├── src/main.cpp
│   ├── IOT_Week_2.ino
│   ├── CEKLIS_VERIFIKASI.md
│   ├── LAPORAN_PRAKTIKUM_WEEK_2.md
│   ├── platformio.ini
│   ├── diagram.json
│   └── wokwi.toml
└── week-3/                  # Proyek Praktikum Minggu 3 (PlatformIO + Arduino IDE)
    ├── src/main.cpp
    ├── include/config.h
    ├── IOT_WEEK_3_INO/
    ├── standalone_i2c_scanner/
    ├── LAPORAN_DAN_PANDUAN.md
    └── platformio.ini
```

---

## 🚀 Cara Menjalankan Salah Satu Minggu di VS Code

Setiap folder (`week-1`, `week-2`, `week-3`) adalah proyek **PlatformIO** mandiri dengan `platformio.ini` masing-masing:
1. Clone repositori ini:
   ```bash
   git clone https://github.com/DwiJuliani/IOT-A2D.git
   ```
2. Di VS Code, pilih **File → Open Folder...** lalu buka langsung salah satu folder minggu (misalnya `IOT-A2D/week-1`, `IOT-A2D/week-2`, atau `IOT-A2D/week-3`).
3. Jalankan **Build / Upload** melalui ekstensi **PlatformIO IDE**, atau jalankan simulasi **Wokwi** (untuk `week-1` dan `week-2`).
