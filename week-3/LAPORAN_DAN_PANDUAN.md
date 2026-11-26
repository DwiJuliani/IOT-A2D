# PANDUAN PRAKTIKUM LAB 2: I2C, OLED, FREERTOS, DAN DEEP SLEEP ESP32

Dokumen ini berisi panduan teknis, skema pengkabelan (wiring), cara demonstrasi 4 Ceklis Verifikasi Laboratorium, serta penjelasan arsitektur kode FreeRTOS untuk modul **ESP32 DevKit V1**.

---

## 1. Skema Pengkabelan (Wiring Diagram)

Semua peranti I2C (**OLED SSD1306** dan **Sensor BMP280**) dihubungkan secara paralel pada bus bersama **SDA (GPIO 21)** dan **SCL (GPIO 22)**.

| Komponen | Pin Modul | Terhubung ke ESP32 | Keterangan |
| :--- | :--- | :--- | :--- |
| **OLED SSD1306 (0x3C)** | VCC | 3V3 | Catu daya 3.3 Volt |
| | GND | GND | Ground bersama |
| | SCL | GPIO 22 | Bus I2C Clock |
| | SDA | GPIO 21 | Bus I2C Data |
| **Sensor BMP280 (0x76)** | VCC / VIN | 3V3 | Catu daya 3.3 Volt |
| | GND | GND | Ground bersama |
| | SCL | GPIO 22 | Bus I2C Clock (paralel) |
| | SDA | GPIO 21 | Bus I2C Data (paralel) |
| | SDO / CSB | GND / VCC | Hubungkan SDO ke GND agar alamat I2C menjadi `0x76` |
| **Tombol EXT0 Wakeup** | Kaki 1 (Tombol) | GPIO 33 | Pin RTC IO untuk trigger Deep Sleep |
| | Kaki 2 (Tombol) | GND | Active-LOW (ditekan = LOW) |
| **Indikator LED** | Anoda (+) | GPIO 2 (Built-in) | On-board LED DevKit (Menyala saat bangun, Mati saat Deep Sleep) |

> **Catatan Penting:** 
> - GPIO 33 adalah pin **RTC_IO** yang mendukung bangun dari tidur mode **EXT0**. Kode sudah mengaktifkan internal pull-up (`rtc_gpio_pullup_en`), sehingga tidak wajib memasang resistor eksternal. Cukup hubungkan push button antara **GPIO 33** dan **GND**.

---

## 2. Cara Kerja 4 Poin Ceklis Verifikasi (Paraf Asisten)

### 📌 Ceklis 1: Pemindaian I2C (Deteksi 0x76 & 0x3C)
- **Implementasi:** Fungsi `scanI2CBus()` dieksekusi saat `setup()`.
- **Hasil Pengujian:** Serial Monitor akan mencetak daftar peranti:
  - `0x3C` : Terdeteksi sebagai OLED SSD1306.
  - `0x76` : Terdeteksi sebagai Sensor BMP280.
- **Cara Demonstrasi:** Buka Serial Monitor pada baud rate `115200`. Tunjukkan baris output pemindaian kepada asisten lab.

### 📌 Ceklis 2: Data Suhu, Tekanan, & Elevasi pada OLED (Tata Letak Grafis Rapi)
- **Implementasi:** Fungsi `renderOLEDGraphics()` menggambar:
  1. *Header Bar* dengan gaya kotak terbalik (*inverted banner*).
  2. Garis pembatas grafis horizontal (`drawFastHLine`).
  3. Baris metrik rapi:
     - **Suhu** (°C) dengan simbol derajat
     - **Tekanan** (hPa)
     - **Elevasi** (meter)
  4. *Footer Bar* menampilkan nomor Boot (`B#X`), sumber wakeup (`W:Timer` / `W:EXT0`), dan hitung mundur menuju tidur (`Slp:Xs`).
- **Cara Demonstrasi:** Tunjukkan layar OLED saat modul dalam keadaan aktif.

### 📌 Ceklis 3: Siklus Deep Sleep (Timer & EXT0)
- **Implementasi:**
  - Modul aktif selama **8 detik** (LED Built-in menyala, OLED menyala).
  - Sebelum tidur, OLED dimatikan (`SSD1306_DISPLAYOFF`), dan LED dimatikan (`digitalWrite(STATUS_LED_PIN, LOW)`).
  - Modul masuk Deep Sleep selama **10 detik**.
- **Cara Demonstrasi:**
  - **Uji Timer (Otomatis):** Biarkan modul tertidur selama 10 detik. Modul akan terbangun secara otomatis ditandai dengan LED menyala kembali dan Serial Monitor mencetak: `[CEKLIS 3] PENYEBAB BANGUN: RTC Timer`.
  - **Uji EXT0 (Manual):** Saat modul sedang tertidur (LED mati), segera tekan tombol yang terhubung ke GPIO 33. Modul akan seketika terbangun dan Serial Monitor mencetak: `[CEKLIS 3] PENYEBAB BANGUN: EXT0 (Tombol)`.

### 📌 Ceklis 4: Persistensi Nilai RTC_DATA_ATTR
- **Implementasi:**
  ```cpp
  RTC_DATA_ATTR int bootCount = 0;
  RTC_DATA_ATTR float rtc_lastTemp = -999.0f;
  RTC_DATA_ATTR float rtc_lastPressure = -999.0f;
  RTC_DATA_ATTR float rtc_lastAltitude = -999.0f;
  ```
- **Cara Demonstrasi:**
  - Pada boot pertama: `bootCount = 1`, modul mencatat status `Cold Boot`.
  - Pada boot kedua dan seterusnya: `bootCount` bertambah (`#2`, `#3`, dst.), dan nilai `rtc_lastTemp`, `rtc_lastPressure`, `rtc_lastAltitude` dari siklus sebelumnya tetap tersimpan di memori RTC Slow RAM tanpa tereset!

---

## 3. Arsitektur FreeRTOS Multi-Tasking (Nilai Kualitas Kode 20%)

Program menggunakan kernel **FreeRTOS** bawaan ESP32 untuk membagi tanggung jawab komputasi secara modular:

```mermaid
flowchart TD
    subgraph Core1 ["ESP32 Core 1"]
        A[TaskSensor] -->|xQueueOverwrite| Q[(sensorQueue)]
        Q -->|xQueuePeek| B[TaskDisplay]
        Q -->|xQueuePeek| C[TaskPowerManager]
    end

    A -->|I2C 0x76| BMP[BMP280 Sensor]
    B -->|I2C 0x3C| OLED[OLED SSD1306]
    C -->|Sleep / Timer / EXT0| RTC[RTC Slow Memory & Deep Sleep]
```

1. **`TaskSensor` (Priority 2):** Bertugas membaca sensor BMP280 setiap 1000 ms dan mengirimkan struct `SensorData` ke FreeRTOS Queue.
2. **`TaskDisplay` (Priority 1):** Mengambil data dari Queue dan menggambar tata letak grafis pada OLED SSD1306.
3. **`TaskPowerManager` (Priority 1):** Mengelola siklus hidup daya (LED ON/OFF, hitung mundur aktif, pemindahan data ke variabel RTC, dan pemanggilan `esp_deep_sleep_start()`).

---

## 4. Cara Menjalankan Project di VS Code

### Opsi A: Menggunakan PlatformIO (Disarankan)
1. Buka folder `week-3` di VS Code.
2. Pastikan ekstensi **PlatformIO IDE** sudah terpasang.
3. Tunggu PlatformIO memuat konfigurasi dari `platformio.ini` (seluruh library Adafruit otomatis diunduh).
4. Hubungkan ESP32 ke laptop via kabel data USB.
5. Klik ikon centang **Build** (✓) di status bar bawah, lalu klik ikon panah **Upload** (➔).
6. Buka **Serial Monitor** (ikon steker listrik di status bar, baud rate `115200`).

### Opsi B: Menggunakan Arduino IDE / Arduino Extension di VS Code
1. Buka berkas [IOT_WEEK_3_INO.ino](IOT_WEEK_3_INO/IOT_WEEK_3_INO.ino).
2. Install library berikut melalui Library Manager:
   - `Adafruit SSD1306`
   - `Adafruit GFX Library`
   - `Adafruit BMP280 Library`
3. Pilih board: `DOIT ESP32 DEVKIT V1`.
4. Upload dan buka Serial Monitor pada baud rate `115200`.

---

## 5. Simulasi Teks Output Serial Monitor

```text
########################################################
       PRAKTIKUM MINGGU 3 - I2C OLED FREERTOS DEEP SLEEP
########################################################
 [CEKLIS 4] NOMOR BOOT SAAT INI : #2
 [CEKLIS 3] PENYEBAB BANGUN     : RTC Timer
 ------------------------------------------------------
 [CEKLIS 4] RIWAYAT PERSISTEN DARI SIKLUS SEBELUMNYA:
  * Suhu Siklus Lalu   : 28.75 C
  * Tekanan Siklus Lalu: 1012.40 hPa
  * Elevasi Siklus Lalu: 36.80 m
  >>> KESIMPULAN: RTC_DATA_ATTR TERBUKTI PERSISTEN! <<<
########################################################

========================================================
    [CEKLIS 1] PEMINDAIAN I2C BUS (SDA: GPIO 21, SCL: GPIO 22)
========================================================
 [+] Peranti I2C terdeteksi pada 0x3C : Layar OLED SSD1306 [0x3C] -> VALID (CEKLIS 1 OK)
 [+] Peranti I2C terdeteksi pada 0x76 : Sensor BMP280 [0x76] -> VALID (CEKLIS 1 OK)
--------------------------------------------------------
 Total peranti ditemukan: 2
 >>> HASIL CEKLIS 1: LULUS (Kedua peranti 0x76 dan 0x3C terdeteksi) <<<
========================================================

[FREERTOS] Semua task (Sensor, Display, PowerManager) berhasil diluncurkan!

[POWER MGR] Modul aktif. Masuk Deep Sleep dalam: 8 detik...
[POWER MGR] Modul aktif. Masuk Deep Sleep dalam: 7 detik...
...
[POWER MGR] Modul aktif. Masuk Deep Sleep dalam: 1 detik...

========================================================
 [CEKLIS 4] PENYIMPANAN MEMORI RTC_DATA_ATTR SELESAI
  -> Nomor Boot Tersimpan    : 2
  -> Riwayat Suhu Terakhir   : 28.82 C
  -> Riwayat Tekanan Terakhir: 1012.35 hPa
  -> Riwayat Elevasi Terakhir: 37.10 m
========================================================

[CEKLIS 3] Mempersiapkan siklus Deep Sleep...
 -> Indikator LED dimatikan (Status: Deep Sleep).
 -> Timer Wakeup diatur: Bangun otomatis setelah 10 detik.
 -> EXT0 Wakeup diatur pada GPIO 33 (Active-LOW Push Button).
 -> Modul sekarang masuk ke Deep Sleep...
```
