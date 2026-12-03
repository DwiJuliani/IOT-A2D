#pragma once

// Konfigurasi Jaringan Wi-Fi (default Wokwi-GUEST untuk simulator)
#define WIFI_SSID       "Wokwi-GUEST"
#define WIFI_PASSWORD   ""

// Alamat Server FastAPI (ganti dengan IP LAN laptop Anda saat uji perangkat fisik)
#define SERVER_HOST     "192.168.1.10"
#define SERVER_PORT     8000
#define NODE_ID         "ESP32_UNIB_01"

// Pemetaan Pin Aman ESP32
#define PIN_POT_LEVEL   34   // ADC1_CH6 (aman saat Wi-Fi aktif)
#define PIN_RELAY_PUMP  4    // Output kontrol pompa air
#define PIN_LED_GUARD   18   // Output LED indikator Auto-Flood Guard

// Interval pengiriman HTTP POST telemetri (ms)
#define TELEMETRY_INTERVAL_MS 2000
#define FLOOD_THRESHOLD_CM    80.0f
