#include <Arduino.h>
#include <ArduinoJson.h>

const char* NODE_ID = "ESP32_UNIB_01";
const int POT_PIN = 34; // ADC1_CH6 (aman saat Wi-Fi aktif)

static uint32_t seq_counter = 0;

void setup() {
  Serial.begin(115200);
  pinMode(POT_PIN, INPUT);
  analogReadResolution(12);
}

void loop() {
  JsonDocument doc;
  int raw_adc = analogRead(POT_PIN);
  float voltage = (raw_adc / 4095.0f) * 3.3f;

  seq_counter++;
  doc["node_id"] = NODE_ID;
  doc["timestamp"] = (uint32_t)(millis() / 1000);
  doc["seq"] = seq_counter;
  doc["temp"] = roundf((25.0f + voltage * 4.0f) * 100.0f) / 100.0f;
  doc["hum"] = roundf((60.0f + ((4095 - raw_adc) / 4095.0f) * 30.0f) * 10.0f) / 10.0f;
  doc["lux"] = (uint32_t)(raw_adc / 4);
  doc["battery"] = roundf((3.6f + (voltage / 3.3f) * 0.6f) * 100.0f) / 100.0f;
  doc["status"] = "ONLINE";

  serializeJson(doc, Serial);
  Serial.println(); // Delimiter frame \r\n
  delay(2000);
}
