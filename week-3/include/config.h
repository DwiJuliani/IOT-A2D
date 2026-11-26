#ifndef CONFIG_H
#define CONFIG_H

#include <Arduino.h>

// ==========================================
// 1. PIN DEFINITIONS (ESP32 DevKit)
// ==========================================
#define I2C_SDA_PIN       21   // Pin SDA I2C default ESP32
#define I2C_SCL_PIN       22   // Pin SCL I2C default ESP32

#define STATUS_LED_PIN    2    // On-board LED ESP32 (indikator aktif vs tidur)
#define WAKEUP_BUTTON_PIN GPIO_NUM_33 // Pin RTC_IO untuk EXT0 Deep Sleep Wakeup (Active LOW)

// ==========================================
// 2. I2C DEVICE ADDRESSES
// ==========================================
#define OLED_I2C_ADDR     0x3C // Alamat I2C Layar OLED SSD1306 (128x64)
#define BMP280_I2C_ADDR   0x76 // Alamat I2C Sensor BMP280 (GND=0x76, VCC=0x77)
#define BMP280_ALT_ADDR   0x77 // Alamat I2C alternatif BMP280

// ==========================================
// 3. OLED DISPLAY CONFIGURATION
// ==========================================
#define SCREEN_WIDTH      128
#define SCREEN_HEIGHT     64
#define OLED_RESET        -1   // Reset pin (-1 jika sharing dengan ESP32 reset)

// ==========================================
// 4. DEEP SLEEP & POWER MANAGEMENT
// ==========================================
#define uS_TO_S_FACTOR    1000000ULL // Konversi mikrodetik ke detik
#define TIME_TO_SLEEP     10         // Durasi Deep Sleep (detik)
#define ACTIVE_TIME_SEC   8          // Durasi aktif menampilkan data sebelum Deep Sleep (detik)

// Tekanan udara rata-rata di permukaan laut (hPa) untuk estimasi ketinggian
#define SEALEVELPRESSURE_HPA (1013.25)

#endif // CONFIG_H
