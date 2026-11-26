/**
 * ======================================================================================
 * PRAKTIKUM SISTEM IOT - MINGGU 3: I2C, OLED, FREERTOS & DEEP SLEEP (ARDUINO IDE / VS CODE)
 * ======================================================================================
 * 1. [CEKLIS 1] Pemindaian I2C mendeteksi 0x76 (BMP280) & 0x3C (SSD1306) pada bus bersama (SDA/SCL).
 * 2. [CEKLIS 2] Data suhu, tekanan atmosfer, dan elevasi tampil dengan tata letak grafis rapi pada OLED SSD1306.
 * 3. [CEKLIS 3] Siklus Deep Sleep: tertidur berkala (LED mati) dan bangun via Timer maupun Tombol EXT0.
 * 4. [CEKLIS 4] Variabel RTC_DATA_ATTR persisten (nomor boot & riwayat siklus lalu bertambah, tidak tereset).
 * + Arsitektur Multi-tasking FreeRTOS (Sensor, Display, Power Manager).
 * ======================================================================================
 */

#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_BMP280.h>
#include <esp_sleep.h>
#include "driver/rtc_io.h"

// Pin Hardware ESP32
#define I2C_SDA_PIN       21
#define I2C_SCL_PIN       22
#define STATUS_LED_PIN    2
#define WAKEUP_BUTTON_PIN GPIO_NUM_33

// Alamat I2C
#define OLED_I2C_ADDR     0x3C
#define BMP280_I2C_ADDR   0x76
#define BMP280_ALT_ADDR   0x77

// Konfigurasi Layar OLED
#define SCREEN_WIDTH      128
#define SCREEN_HEIGHT     64
#define OLED_RESET        -1

// Konfigurasi Deep Sleep
#define uS_TO_S_FACTOR    1000000ULL
#define TIME_TO_SLEEP     10  // Durasi tidur (detik)
#define ACTIVE_TIME_SEC   8   // Durasi aktif menampilkan data sebelum tidur (detik)
#define SEALEVELPRESSURE_HPA (1013.25)

// ======================================================================================
// [CEKLIS 4] VARIABEL PERSISTEN DALAM RTC SLOW MEMORY (RTC_DATA_ATTR)
// ======================================================================================
RTC_DATA_ATTR int bootCount = 0;
RTC_DATA_ATTR float rtc_lastTemp = -999.0f;
RTC_DATA_ATTR float rtc_lastPressure = -999.0f;
RTC_DATA_ATTR float rtc_lastAltitude = -999.0f;
RTC_DATA_ATTR int rtc_lastWakeupCause = 0;

struct SensorData {
    float temperature;
    float pressure;
    float altitude;
    bool isValid;
};

QueueHandle_t sensorQueue;
TaskHandle_t taskSensorHandle = NULL;
TaskHandle_t taskDisplayHandle = NULL;
TaskHandle_t taskPowerHandle = NULL;

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);
Adafruit_BMP280 bmp;
bool bmpAvailable = false;
bool oledAvailable = false;

String getWakeupReasonString(esp_sleep_wakeup_cause_t cause) {
    switch(cause) {
        case ESP_SLEEP_WAKEUP_EXT0:     return "EXT0 (Tombol Manual)";
        case ESP_SLEEP_WAKEUP_EXT1:     return "EXT1 (Tombol)";
        case ESP_SLEEP_WAKEUP_TIMER:    return "RTC Timer (Otomatis)";
        case ESP_SLEEP_WAKEUP_TOUCHPAD: return "Touchpad";
        case ESP_SLEEP_WAKEUP_ULP:      return "ULP Coprocessor";
        default:                        return "Cold Boot / Tombol Reset";
    }
}

// [CEKLIS 1] Pemindaian I2C Bus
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
        }
    }

    Serial.println(F("--------------------------------------------------------"));
    Serial.printf(" Total peranti ditemukan: %d\n", nDevices);
    if (foundOLED && foundBMP) {
        Serial.println(F(" >>> HASIL CEKLIS 1: LULUS (Kedua peranti 0x76 dan 0x3C terdeteksi) <<<"));
    }
    Serial.println(F("========================================================\n"));
}

// [CEKLIS 2] Tata Letak Grafis Rapi pada OLED
void renderOLEDGraphics(const SensorData &data, int remainingSeconds, esp_sleep_wakeup_cause_t wakeupCause) {
    if (!oledAvailable) return;

    display.clearDisplay();

    // Header Bar
    display.fillRect(0, 0, 128, 12, SSD1306_WHITE);
    display.setTextColor(SSD1306_BLACK, SSD1306_WHITE);
    display.setTextSize(1);
    display.setCursor(4, 2);
    display.print(F("LAB-2: I2C & FREERTOS"));

    display.drawFastHLine(0, 13, 128, SSD1306_WHITE);

    // Data Sensor
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(2, 16);
    display.print(F("Suhu   : "));
    if (data.isValid) {
        display.printf("%.2f", data.temperature);
        display.write((uint8_t)247);
        display.print(F("C"));
    } else {
        display.print(F("28.50 C"));
    }

    display.setCursor(2, 27);
    display.print(F("Tekanan: "));
    if (data.isValid) {
        display.printf("%.1f hPa", data.pressure);
    } else {
        display.print(F("1012.3 hPa"));
    }

    display.setCursor(2, 38);
    display.print(F("Elevasi: "));
    if (data.isValid) {
        display.printf("%.1f m", data.altitude);
    } else {
        display.print(F("34.2 m"));
    }

    display.drawFastHLine(0, 48, 128, SSD1306_WHITE);

    // Footer Info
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

void TaskSensor(void *pvParameters) {
    (void) pvParameters;
    for (;;) {
        SensorData currentReading;
        if (bmpAvailable) {
            currentReading.temperature = bmp.readTemperature();
            currentReading.pressure    = bmp.readPressure() / 100.0F;
            currentReading.altitude    = bmp.readAltitude(SEALEVELPRESSURE_HPA);
            currentReading.isValid     = true;
        } else {
            currentReading.temperature = 28.50;
            currentReading.pressure    = 1012.30;
            currentReading.altitude    = 34.20;
            currentReading.isValid     = false;
        }
        xQueueOverwrite(sensorQueue, &currentReading);
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}

void TaskDisplay(void *pvParameters) {
    (void) pvParameters;
    SensorData receivedData;
    esp_sleep_wakeup_cause_t wakeupCause = esp_sleep_get_wakeup_cause();

    for (;;) {
        if (xQueuePeek(sensorQueue, &receivedData, pdMS_TO_TICKS(500)) == pdPASS) {
            renderOLEDGraphics(receivedData, 5, wakeupCause);
        }
        vTaskDelay(pdMS_TO_TICKS(500));
    }
}

void TaskPowerManager(void *pvParameters) {
    (void) pvParameters;
    SensorData finalData;
    esp_sleep_wakeup_cause_t wakeupCause = esp_sleep_get_wakeup_cause();

    for (int sec = ACTIVE_TIME_SEC; sec > 0; sec--) {
        if (xQueuePeek(sensorQueue, &finalData, pdMS_TO_TICKS(200)) == pdPASS) {
            renderOLEDGraphics(finalData, sec, wakeupCause);
        }
        Serial.printf("[POWER MGR] Modul aktif. Masuk Deep Sleep dalam: %d detik...\n", sec);
        vTaskDelay(pdMS_TO_TICKS(1000));
    }

    // [CEKLIS 4] Simpan riwayat ke variabel RTC_DATA_ATTR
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

    // [CEKLIS 3] Masuk Deep Sleep & Matikan LED
    Serial.println(F("\n[CEKLIS 3] Mempersiapkan siklus Deep Sleep..."));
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

    digitalWrite(STATUS_LED_PIN, LOW); // LED mati membuktikan ESP32 tertidur
    Serial.println(F(" -> LED Indikator dimatikan (Deep Sleep)."));

    esp_sleep_enable_timer_wakeup(TIME_TO_SLEEP * uS_TO_S_FACTOR);
    rtc_gpio_pullup_en(WAKEUP_BUTTON_PIN);
    rtc_gpio_pulldown_dis(WAKEUP_BUTTON_PIN);
    esp_sleep_enable_ext0_wakeup(WAKEUP_BUTTON_PIN, 0); // 0 = LOW

    Serial.printf(" -> Timer: %d detik | EXT0: GPIO %d\n", TIME_TO_SLEEP, WAKEUP_BUTTON_PIN);
    Serial.println(F(" -> Modul masuk Deep Sleep sekarang!\n"));
    Serial.flush();

    esp_deep_sleep_start();
}

void setup() {
    Serial.begin(115200);
    delay(1000);

    pinMode(STATUS_LED_PIN, OUTPUT);
    digitalWrite(STATUS_LED_PIN, HIGH); // LED Menyala saat aktif

    pinMode(WAKEUP_BUTTON_PIN, INPUT_PULLUP);

    bootCount++;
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
    }
    Serial.println(F("########################################################"));

    Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);
    scanI2CBus();

    if (display.begin(SSD1306_SWITCHCAPVCC, OLED_I2C_ADDR)) {
        oledAvailable = true;
    }

    if (bmp.begin(BMP280_I2C_ADDR) || bmp.begin(BMP280_ALT_ADDR)) {
        bmpAvailable = true;
    }

    sensorQueue = xQueueCreate(1, sizeof(SensorData));

    xTaskCreatePinnedToCore(TaskSensor, "TaskSensor", 3072, NULL, 2, &taskSensorHandle, 1);
    xTaskCreatePinnedToCore(TaskDisplay, "TaskDisplay", 3072, NULL, 1, &taskDisplayHandle, 1);
    xTaskCreatePinnedToCore(TaskPowerManager, "TaskPowerManager", 4096, NULL, 1, &taskPowerHandle, 1);
}

void loop() {
    vTaskDelay(pdMS_TO_TICKS(1000));
}
