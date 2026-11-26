/**
 * ======================================================================================
 * PRAKTIKUM SISTEM IOT - MINGGU 3: I2C, OLED, FREERTOS & DEEP SLEEP
 * ======================================================================================
 * Program ini memenuhi 4 Ceklis Verifikasi Praktikum Lab-2:
 * 1. [CEKLIS 1] Pemindaian I2C mendeteksi 0x76 (BMP280) & 0x3C (SSD1306) pada bus bersama (SDA/SCL).
 * 2. [CEKLIS 2] Data suhu, tekanan atmosfer, dan elevasi tampil dengan tata letak grafis rapi pada OLED.
 * 3. [CEKLIS 3] Siklus Deep Sleep: tertidur berkala (LED mati) dan bangun via Timer maupun Tombol EXT0.
 * 4. [CEKLIS 4] Variabel RTC_DATA_ATTR persisten (nomor boot & riwayat siklus lalu bertambah, tidak tereset).
 * + Arsitektur Multi-tasking FreeRTOS (Queue & Tasks terpisah untuk Sensor, Display, & Power Management).
 * ======================================================================================
 */

#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_BMP280.h>
#include <esp_sleep.h>
#include "driver/rtc_io.h"
#include "config.h"

// ======================================================================================
// [CEKLIS 4] VARIABEL PERSISTEN DALAM RTC SLOW MEMORY (RTC_DATA_ATTR)
// Variabel dengan atribut ini TIDAK AKAN HILANG / TERESET saat ESP32 masuk Deep Sleep.
// ======================================================================================
RTC_DATA_ATTR int bootCount = 0;
RTC_DATA_ATTR float rtc_lastTemp = -999.0f;
RTC_DATA_ATTR float rtc_lastPressure = -999.0f;
RTC_DATA_ATTR float rtc_lastAltitude = -999.0f;
RTC_DATA_ATTR int rtc_lastWakeupCause = 0; // 0=ColdBoot, 1=Timer, 2=EXT0

// Struktur Data untuk Komunikasi Antar-Task FreeRTOS via Queue
struct SensorData {
    float temperature;
    float pressure;
    float altitude;
    bool isValid;
};

// Handle FreeRTOS
QueueHandle_t sensorQueue;
TaskHandle_t taskSensorHandle = NULL;
TaskHandle_t taskDisplayHandle = NULL;
TaskHandle_t taskPowerHandle = NULL;

// Objek Periferal Hardware
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);
Adafruit_BMP280 bmp;
bool bmpAvailable = false;
bool oledAvailable = false;

// ======================================================================================
// FUNGSI BANTU: MENDAPATKAN SUMBER BANGUN TIDUR (WAKEUP CAUSE)
// ======================================================================================
String getWakeupReasonString(esp_sleep_wakeup_cause_t cause) {
    switch(cause) {
        case ESP_SLEEP_WAKEUP_EXT0:     return "EXT0 (Tombol)";
        case ESP_SLEEP_WAKEUP_EXT1:     return "EXT1 (Tombol)";
        case ESP_SLEEP_WAKEUP_TIMER:    return "RTC Timer";
        case ESP_SLEEP_WAKEUP_TOUCHPAD: return "Touchpad";
        case ESP_SLEEP_WAKEUP_ULP:      return "ULP Coprocessor";
        default:                        return "Cold Boot / Reset";
    }
}

// ======================================================================================
// [CEKLIS 1] PEMINDAIAN I2C (I2C SCANNER)
// Memindai seluruh alamat I2C (0x01 - 0x7F) pada bus bersama SDA (21) & SCL (22).
// ======================================================================================
void scanI2CBus() {
    Serial.println(F("\n========================================================"));
    Serial.println(F("    [CEKLIS 1] PEMINDAIAN I2C BUS (SDA: GPIO 21, SCL: GPIO 22)"));
    Serial.println(F("========================================================"));
    
    byte error, address;
    int nDevices = 0;
    bool foundOLED = false;
    bool foundBMP = false;

    for (address = 1; address < 127; address++) {
        Wire.beginTransmission(address);
        error = Wire.endTransmission();

        if (error == 0) {
            Serial.printf(" [+] Peranti I2C terdeteksi pada 0x%02X : ", address);
            if (address == OLED_I2C_ADDR) {
                Serial.println(F("Layar OLED SSD1306 [0x3C] -> VALID (CEKLIS 1 OK)"));
                foundOLED = true;
            } else if (address == BMP280_I2C_ADDR || address == BMP280_ALT_ADDR) {
                Serial.printf("Sensor BMP280 [0x%02X] -> VALID (CEKLIS 1 OK)\n", address);
                foundBMP = true;
            } else {
                Serial.println(F("Peranti I2C lain"));
            }
            nDevices++;
        } else if (error == 4) {
            Serial.printf(" [!] Error tidak dikenal pada alamat 0x%02X\n", address);
        }
    }

    Serial.println(F("--------------------------------------------------------"));
    if (nDevices == 0) {
        Serial.println(F(" [GAGAL] Tidak ada peranti I2C yang ditemukan! Periksa kabel SDA/SCL."));
    } else {
        Serial.printf(" Total peranti ditemukan: %d\n", nDevices);
        if (foundOLED && foundBMP) {
            Serial.println(F(" >>> HASIL CEKLIS 1: LULUS (Kedua peranti 0x76 dan 0x3C terdeteksi) <<<"));
        } else {
            Serial.println(F(" [PERINGATAN] Salah satu peranti (0x3C atau 0x76) belum terdeteksi sempurna."));
        }
    }
    Serial.println(F("========================================================\n"));
}

// ======================================================================================
// [CEKLIS 2] TATA LETAK GRAFIS RAPI PADA LAYAR OLED SSD1306
// ======================================================================================
void renderOLEDGraphics(const SensorData &data, int remainingSeconds, esp_sleep_wakeup_cause_t wakeupCause) {
    if (!oledAvailable) return;

    display.clearDisplay();

    // 1. Header Bar Grafis (Inverted Box)
    display.fillRect(0, 0, 128, 12, SSD1306_WHITE);
    display.setTextColor(SSD1306_BLACK, SSD1306_WHITE);
    display.setTextSize(1);
    display.setCursor(4, 2);
    display.print(F("LAB-2: I2C & FREERTOS"));

    // 2. Garis Pembatas
    display.drawFastHLine(0, 13, 128, SSD1306_WHITE);

    // 3. Area Data Sensor (Suhu, Tekanan, Elevasi)
    display.setTextColor(SSD1306_WHITE);
    
    // Baris Suhu
    display.setCursor(2, 16);
    display.print(F("Suhu   : "));
    if (data.isValid) {
        display.printf("%.2f", data.temperature);
        display.write((uint8_t)247); // Karakter derajat (°)
        display.print(F("C"));
    } else {
        display.print(F("N/A"));
    }

    // Baris Tekanan
    display.setCursor(2, 27);
    display.print(F("Tekanan: "));
    if (data.isValid) {
        display.printf("%.1f hPa", data.pressure);
    } else {
        display.print(F("N/A"));
    }

    // Baris Elevasi
    display.setCursor(2, 38);
    display.print(F("Elevasi: "));
    if (data.isValid) {
        display.printf("%.1f m", data.altitude);
    } else {
        display.print(F("N/A"));
    }

    // 4. Garis Pembatas Bawah
    display.drawFastHLine(0, 48, 128, SSD1306_WHITE);

    // 5. Footer Informasi: Boot Count, Wakeup Source & Hitung Mundur Sleep
    display.setTextSize(1);
    display.setCursor(2, 52);
    display.printf("B#%d", bootCount);

    display.setCursor(38, 52);
    if (wakeupCause == ESP_SLEEP_WAKEUP_EXT0) {
        display.print(F("W:EXT0"));
    } else if (wakeupCause == ESP_SLEEP_WAKEUP_TIMER) {
        display.print(F("W:Timer"));
    } else {
        display.print(F("W:Boot"));
    }

    display.setCursor(88, 52);
    display.printf("Slp:%ds", remainingSeconds);

    display.display();
}

// ======================================================================================
// FREERTOS TASK 1: MEMBACA SENSOR BMP280 SECARA PERIODIK
// ======================================================================================
void TaskSensor(void *pvParameters) {
    (void) pvParameters;

    for (;;) {
        SensorData currentReading;
        if (bmpAvailable) {
            currentReading.temperature = bmp.readTemperature();
            currentReading.pressure    = bmp.readPressure() / 100.0F; // Konversi Pa ke hPa
            currentReading.altitude    = bmp.readAltitude(SEALEVELPRESSURE_HPA);
            currentReading.isValid     = true;
        } else {
            // Nilai dummy jika sensor belum terpasang saat pengujian
            currentReading.temperature = 28.50;
            currentReading.pressure    = 1012.30;
            currentReading.altitude    = 34.20;
            currentReading.isValid     = false;
        }

        // Kirim data ke Queue (Overwrite bila penuh)
        xQueueOverwrite(sensorQueue, &currentReading);

        // Delay task 1000 ms (FreeRTOS non-blocking delay)
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}

// ======================================================================================
// FREERTOS TASK 2: MENAMPILKAN DATA PADA OLED SSD1306
// ======================================================================================
void TaskDisplay(void *pvParameters) {
    (void) pvParameters;
    SensorData receivedData;
    esp_sleep_wakeup_cause_t wakeupCause = esp_sleep_get_wakeup_cause();

    for (;;) {
        // Ambil data terbaru dari Queue
        if (xQueuePeek(sensorQueue, &receivedData, pdMS_TO_TICKS(500)) == pdPASS) {
            // Hitung sisa waktu sebelum Deep Sleep
            // TaskPowerManager mengontrol lifecycle, di sini kita render grafis
            renderOLEDGraphics(receivedData, 5, wakeupCause);
        }
        vTaskDelay(pdMS_TO_TICKS(500));
    }
}

// ======================================================================================
// FREERTOS TASK 3: POWER MANAGER & DEEP SLEEP SEQUENCER [CEKLIS 3 & 4]
// Mengontrol indikator LED, countdown aktif, menyimpan data ke RTC, lalu Deep Sleep.
// ======================================================================================
void TaskPowerManager(void *pvParameters) {
    (void) pvParameters;

    SensorData finalData;
    esp_sleep_wakeup_cause_t wakeupCause = esp_sleep_get_wakeup_cause();

    // Loop hitung mundur durasi aktif
    for (int sec = ACTIVE_TIME_SEC; sec > 0; sec--) {
        if (xQueuePeek(sensorQueue, &finalData, pdMS_TO_TICKS(200)) == pdPASS) {
            renderOLEDGraphics(finalData, sec, wakeupCause);
        }

        Serial.printf("[POWER MGR] Modul aktif. Masuk Deep Sleep dalam: %d detik...\n", sec);
        vTaskDelay(pdMS_TO_TICKS(1000));
    }

    // ==================================================================================
    // [CEKLIS 4] SIMPAN DATA KE VARIABEL RTC_DATA_ATTR SEBELUM TIDUR
    // ==================================================================================
    if (xQueuePeek(sensorQueue, &finalData, 0) == pdPASS && finalData.isValid) {
        rtc_lastTemp     = finalData.temperature;
        rtc_lastPressure = finalData.pressure;
        rtc_lastAltitude = finalData.altitude;
    }
    rtc_lastWakeupCause = (int)wakeupCause;

    Serial.println(F("\n========================================================"));
    Serial.println(F(" [CEKLIS 4] PENYIMPANAN MEMORI RTC_DATA_ATTR SELESAI"));
    Serial.printf("  -> Nomor Boot Tersimpan    : %d\n", bootCount);
    Serial.printf("  -> Riwayat Suhu Terakhir   : %.2f C\n", rtc_lastTemp);
    Serial.printf("  -> Riwayat Tekanan Terakhir: %.2f hPa\n", rtc_lastPressure);
    Serial.printf("  -> Riwayat Elevasi Terakhir: %.2f m\n", rtc_lastAltitude);
    Serial.println(F("========================================================"));

    // ==================================================================================
    // [CEKLIS 3] MEMPERSIAPKAN DAN MEMULAI DEEP SLEEP
    // ==================================================================================
    Serial.println(F("\n[CEKLIS 3] Mempersiapkan siklus Deep Sleep..."));
    
    // 1. Matikan Tampilan OLED untuk menghemat konsumsi daya selama tidur
    if (oledAvailable) {
        display.clearDisplay();
        display.setTextSize(1);
        display.setTextColor(SSD1306_WHITE);
        display.setCursor(10, 24);
        display.print(F("Zzz... DEEP SLEEP"));
        display.setCursor(10, 40);
        display.print(F("Bangun: Timer / EXT0"));
        display.display();
        vTaskDelay(pdMS_TO_TICKS(800));
        display.ssd1306_command(SSD1306_DISPLAYOFF);
    }

    // 2. Matikan Indikator LED (Bukti bahwa modul tidur berkala)
    digitalWrite(STATUS_LED_PIN, LOW);
    Serial.println(F(" -> Indikator LED dimatikan (Status: Deep Sleep)."));

    // 3. Konfigurasi Timer Wakeup (Bangun otomatis setelah TIME_TO_SLEEP detik)
    esp_sleep_enable_timer_wakeup(TIME_TO_SLEEP * uS_TO_S_FACTOR);
    Serial.printf(" -> Timer Wakeup diatur: Bangun otomatis setelah %d detik.\n", TIME_TO_SLEEP);

    // 4. Konfigurasi Tombol Wakeup EXT0 (Bangun manual saat tombol ditekan ke GND)
    // GPIO 33 diatur dengan internal pull-up RTC agar tidak floating
    rtc_gpio_pullup_en(WAKEUP_BUTTON_PIN);
    rtc_gpio_pulldown_dis(WAKEUP_BUTTON_PIN);
    esp_sleep_enable_ext0_wakeup(WAKEUP_BUTTON_PIN, 0); // 0 = Tingkat logika LOW (saat tombol ditekan)
    Serial.printf(" -> EXT0 Wakeup diatur pada GPIO %d (Active-LOW Push Button).\n", WAKEUP_BUTTON_PIN);

    Serial.println(F(" -> Modul sekarang masuk ke Deep Sleep...\n"));
    Serial.flush(); // Pastikan seluruh log serial terkirim sebelum tidur

    // 5. Masuk ke mode Deep Sleep
    esp_deep_sleep_start();
}

// ======================================================================================
// ARDUINO SETUP
// ======================================================================================
void setup() {
    // 1. Inisialisasi Serial Monitor
    Serial.begin(115200);
    delay(1000); // Tunggu Serial stabil

    // 2. Inisialisasi Indikator LED (Menyala saat mode aktif)
    pinMode(STATUS_LED_PIN, OUTPUT);
    digitalWrite(STATUS_LED_PIN, HIGH); // LED AKTIF / MENYALA

    // 3. Inisialisasi Tombol EXT0 dengan internal pullup
    pinMode(WAKEUP_BUTTON_PIN, INPUT_PULLUP);

    // ==================================================================================
    // [CEKLIS 4] VERIFIKASI PERSISTENSI VARIABEL RTC_DATA_ATTR SAAT BOOT
    // ==================================================================================
    bootCount++; // Bertambah setiap siklus bangun dan TIDAK TERESET
    esp_sleep_wakeup_cause_t wakeupReason = esp_sleep_get_wakeup_cause();

    Serial.println(F("\n########################################################"));
    Serial.println(F("       PRAKTIKUM MINGGU 3 - I2C OLED FREERTOS DEEP SLEEP"));
    Serial.println(F("########################################################"));
    Serial.printf(" [CEKLIS 4] NOMOR BOOT SAAT INI : #%d\n", bootCount);
    Serial.printf(" [CEKLIS 3] PENYEBAB BANGUN     : %s\n", getWakeupReasonString(wakeupReason).c_str());

    if (bootCount > 1) {
        Serial.println(F(" ------------------------------------------------------"));
        Serial.println(F(" [CEKLIS 4] RIWAYAT PERSISTEN DARI SIKLUS SEBELUMNYA:"));
        Serial.printf("  * Suhu Siklus Lalu   : %.2f C\n", rtc_lastTemp);
        Serial.printf("  * Tekanan Siklus Lalu: %.2f hPa\n", rtc_lastPressure);
        Serial.printf("  * Elevasi Siklus Lalu: %.2f m\n", rtc_lastAltitude);
        Serial.println(F("  >>> KESIMPULAN: RTC_DATA_ATTR TERBUKTI PERSISTEN! <<<"));
    } else {
        Serial.println(F(" [INFO] Ini adalah Boot Pertama (Cold Boot / Reset)."));
    }
    Serial.println(F("########################################################"));

    // 4. Inisialisasi Bus I2C bersama (SDA: 21, SCL: 22)
    Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);

    // 5. [CEKLIS 1] Lakukan Pemindaian I2C untuk mendeteksi 0x76 & 0x3C
    scanI2CBus();

    // 6. Inisialisasi Layar OLED SSD1306 (0x3C)
    if (display.begin(SSD1306_SWITCHCAPVCC, OLED_I2C_ADDR)) {
        oledAvailable = true;
        display.clearDisplay();
        display.setTextColor(SSD1306_WHITE);
        display.setTextSize(1);
        display.setCursor(16, 20);
        display.println(F("OLED SSD1306 OK"));
        display.setCursor(16, 35);
        display.printf("Boot Count: #%d\n", bootCount);
        display.display();
        delay(1200);
    } else {
        Serial.println(F("[ERROR] Layar OLED SSD1306 gagal diinisialisasi!"));
    }

    // 7. Inisialisasi Sensor BMP280 (0x76 atau 0x77)
    if (bmp.begin(BMP280_I2C_ADDR)) {
        bmpAvailable = true;
        Serial.println(F("[OK] Sensor BMP280 terdeteksi pada 0x76."));
    } else if (bmp.begin(BMP280_ALT_ADDR)) {
        bmpAvailable = true;
        Serial.println(F("[OK] Sensor BMP280 terdeteksi pada alamat alternatif 0x77."));
    } else {
        Serial.println(F("[PERINGATAN] BMP280 tidak merespons. Memakai data emulasi untuk demo."));
        bmpAvailable = false;
    }

    // 8. Membuat Queue FreeRTOS untuk Komunikasi Sensor -> Display
    sensorQueue = xQueueCreate(1, sizeof(SensorData));

    // ==================================================================================
    // MEMBUAT FREERTOS TASKS
    // Menilai Kualitas Kode & FreeRTOS Tasking (20% Nilai Lab)
    // ==================================================================================
    xTaskCreatePinnedToCore(
        TaskSensor,          // Fungsi Task
        "TaskSensor",        // Nama Task
        3072,                // Stack Size
        NULL,                // Parameter
        2,                   // Prioritas (Tinggi)
        &taskSensorHandle,   // Task Handle
        1                    // Jalankan di Core 1
    );

    xTaskCreatePinnedToCore(
        TaskDisplay,         // Fungsi Task
        "TaskDisplay",       // Nama Task
        3072,                // Stack Size
        NULL,                // Parameter
        1,                   // Prioritas (Sedang)
        &taskDisplayHandle,  // Task Handle
        1                    // Jalankan di Core 1
    );

    xTaskCreatePinnedToCore(
        TaskPowerManager,    // Fungsi Task
        "TaskPowerManager",  // Nama Task
        4096,                // Stack Size
        NULL,                // Parameter
        1,                   // Prioritas
        &taskPowerHandle,    // Task Handle
        1                    // Jalankan di Core 1
    );

    Serial.println(F("[FREERTOS] Semua task (Sensor, Display, PowerManager) berhasil diluncurkan!\n"));
}

// ======================================================================================
// ARDUINO LOOP
// Kosong karena seluruh eksekusi dikelola oleh scheduler FreeRTOS.
// ======================================================================================
void loop() {
    vTaskDelay(pdMS_TO_TICKS(1000));
}
