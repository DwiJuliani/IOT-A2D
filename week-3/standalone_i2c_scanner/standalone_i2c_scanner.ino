/**
 * ======================================================================================
 * STANDALONE I2C SCANNER - ESP32
 * ======================================================================================
 * Khusus untuk Verifikasi CEKLIS 1:
 * "Pemindaian I2C berhasil mendeteksi kedua peranti (0x76 dan 0x3C) pada bus bersama SDA/SCL"
 * ======================================================================================
 */

#include <Arduino.h>
#include <Wire.h>

#define I2C_SDA_PIN 21
#define I2C_SCL_PIN 22

void setup() {
    Serial.begin(115200);
    while (!Serial);
    delay(1000);

    Serial.println(F("\n========================================================"));
    Serial.println(F("         ESP32 I2C BUS SCANNER - PRAKTIKUM LAB 2"));
    Serial.println(F("========================================================"));
    Serial.printf(" Inisialisasi I2C: SDA = GPIO %d, SCL = GPIO %d\n\n", I2C_SDA_PIN, I2C_SCL_PIN);

    Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);
}

void loop() {
    byte error, address;
    int nDevices = 0;
    bool foundOLED = false;
    bool foundBMP = false;

    Serial.println(F("Memulai pemindaian bus I2C (0x01 - 0x7F)..."));

    for (address = 1; address < 127; address++) {
        Wire.beginTransmission(address);
        error = Wire.endTransmission();

        if (error == 0) {
            Serial.printf(" [OK] Peranti ditemukan pada alamat heksadesimal 0x%02X : ", address);

            if (address == 0x3C) {
                Serial.println(F(">>> Layar OLED SSD1306 (128x64) [LULUS] <<<"));
                foundOLED = true;
            } else if (address == 0x76) {
                Serial.println(F(">>> Sensor Tekanan/Suhu BMP280 (SDO=GND) [LULUS] <<<"));
                foundBMP = true;
            } else if (address == 0x77) {
                Serial.println(F(">>> Sensor Tekanan/Suhu BMP280 (SDO=VCC) [LULUS] <<<"));
                foundBMP = true;
            } else {
                Serial.println(F("Peranti I2C lainnya"));
            }
            nDevices++;
        } else if (error == 4) {
            Serial.printf(" [!] Error tidak dikenal pada alamat 0x%02X\n", address);
        }
    }

    Serial.println(F("--------------------------------------------------------"));
    if (nDevices == 0) {
        Serial.println(F(" [GAGAL] Tidak ada peranti I2C ditemukan."));
        Serial.println(F(" Periksa sambungan: VCC (3.3V), GND, SDA (GPIO 21), SCL (GPIO 22)."));
    } else {
        Serial.printf(" Selesai memindai. Total peranti terhubung: %d\n", nDevices);
        if (foundOLED && foundBMP) {
            Serial.println(F(" >>> STATUS: CEKLIS 1 VERIFIKASI LULUS 100% <<<"));
        } else {
            Serial.println(F(" [CATATAN] Pastikan kedua modul 0x3C dan 0x76 terhubung bersamaan ke SDA/SCL."));
        }
    }
    Serial.println(F("========================================================\n"));

    delay(5000); // Ulangi pemindaian setiap 5 detik
}
