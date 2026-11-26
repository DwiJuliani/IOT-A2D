# Proyek Praktikum IoT Minggu 3: I2C, OLED SSD1306, FreeRTOS & Deep Sleep

Project ini dibuat khusus untuk memenuhi **4 Ceklis Verifikasi Praktikum Lab-2 (Paraf Asisten Laboratorium)** pada modul ESP32.

## Struktur File di VS Code

- **`platformio.ini`** : Konfigurasi PlatformIO siap pakai lengkap dengan seluruh library dependencies (Adafruit SSD1306, Adafruit BMP280, Adafruit GFX).
- **`src/main.cpp`** : Program utama berbasis FreeRTOS (Task Sensor, Task Display, Task Power Manager) yang memenuhi Ceklis 1, 2, 3, dan 4.
- **`include/config.h`** : Definisi pin GPIO (SDA, SCL, LED, Push Button EXT0) dan konfigurasi interval tidur.
- **`IOT_WEEK_3_INO/IOT_WEEK_3_INO.ino`** : Format Arduino sketch mandiri (.ino) bagi pengguna Arduino IDE atau Arduino VS Code Extension.
- **`standalone_i2c_scanner/standalone_i2c_scanner.ino`** : Sketch khusus pemindaian I2C independen untuk demonstrasi langsung Ceklis 1.
- **`LAPORAN_DAN_PANDUAN.md`** : Panduan lengkap skematik perkabelan (wiring), cara demonstrasi ke asisten lab, arsitektur FreeRTOS, dan simulasi output Serial Monitor.

## Ringkasan 4 Poin Ceklis Verifikasi

| No | Poin Verifikasi Asisten | Status Kode | Implementasi |
| :--- | :--- | :--- | :--- |
| **1** | Pemindaian I2C berhasil mendeteksi peranti `0x76` dan `0x3C` pada bus bersama SDA/SCL | ✅ Siap Uji | Fungsi `scanI2CBus()` otomatis memindai dan mencetak status kedua alamat I2C saat boot. |
| **2** | Data suhu, tekanan atmosfer, dan estimasi elevasi tampil rapi pada OLED SSD1306 | ✅ Siap Uji | Fungsi `renderOLEDGraphics()` menyajikan tampilan GUI dengan *header bar*, metrik rapi (°C, hPa, m), dan *footer status*. |
| **3** | Siklus Deep Sleep: modul tertidur berkala (LED mati) dan bangun via Timer & EXT0 | ✅ Siap Uji | Modul aktif selama 8 detik (LED ON), lalu masuk Deep Sleep (LED OFF). Bangun otomatis setelah 10 detik (Timer) atau manual ditekan (Tombol GPIO 33). |
| **4** | Nilai variabel `RTC_DATA_ATTR` terbukti persisten (nomor boot & riwayat bertambah) | ✅ Siap Uji | Menggunakan `RTC_DATA_ATTR int bootCount` dan `rtc_lastTemp`, nilai tidak hilang dan terus bertambah antar-siklus. |

Silakan buka [LAPORAN_DAN_PANDUAN.md](LAPORAN_DAN_PANDUAN.md) untuk panduan pengkabelan dan petunjuk detail pengujian.
