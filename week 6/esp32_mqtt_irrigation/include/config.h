#pragma once

// Kredensial Wi-Fi (default simulator Wokwi)
#define WIFI_SSID       "Wokwi-GUEST"
#define WIFI_PASSWORD   ""

// Konfigurasi Broker MQTT:
// - Untuk Wokwi Cloud -> gunakan broker publik (mis. "broker.hivemq.com") atau tunnel ngrok/Wokwi Gateway
// - Untuk ESP32 fisik / Wokwi VS Code lokal -> ganti dengan IP LAN host Docker Mosquitto (port 1883)
#define MQTT_HOST       "broker.hivemq.com"
#define MQTT_PORT       1883
#define MQTT_CLIENT_ID  "esp32_unib_irigasi_01"
#define MQTT_KEEPALIVE  10

// Hirarki Topik MQTT
#define TOPIC_STATUS        "unib/iot/irigasi/esp32_01/status"
#define TOPIC_TELEMETRY     "unib/iot/irigasi/esp32_01/telemetry"
#define TOPIC_LED_CMD       "unib/iot/irigasi/esp32_01/led/cmd"
#define TOPIC_LED_STATE     "unib/iot/irigasi/esp32_01/led/state"
#define TOPIC_MODE_CMD      "unib/iot/irigasi/esp32_01/mode/cmd"
#define TOPIC_ALERT         "unib/iot/irigasi/esp32_01/alert"

// Pemetaan Pin Aman ESP32
#define PIN_SOIL_ADC        34   // ADC1_CH6 (sensor kelembaban tanah / potensiometer)
#define PIN_LED_IRIGASI     4    // LED Hijau / Relay katup irigasi
#define PIN_LED_ALERT       18   // LED Merah indikator C6 Watchdog Cutoff / Offline
#define PIN_BTN_MODE        26   // Push-button internal pull-up untuk ganti mode / reset

// Parameter Modifikasi C6 (Auto-Irrigation + Max-Run Safety Watchdog)
#define TELEMETRY_INTERVAL_MS   3000
#define WATCHDOG_MAX_RUN_MS     25000UL
#define MOISTURE_LOW_ON         35.0f
#define MOISTURE_HIGH_OFF       60.0f
