#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include "config.h"

WiFiClient espClient;
PubSubClient mqtt(espClient);

bool irrigationOn = false;
bool autoMode = false; // Default MANUAL agar mudah dikendalikan dari MQTT Explorer
bool watchdogTripped = false;
unsigned long irrigationStartMs = 0;
unsigned long maxRunLimitMs = WATCHDOG_MAX_RUN_MS;
unsigned long lastTelemetryMs = 0;
unsigned long lastReconnectAttemptMs = 0;
bool lastButtonState = HIGH;

void publishLedState(const char* source) {
  JsonDocument doc;
  doc["led"] = irrigationOn ? "ON" : "OFF";
  doc["mode"] = autoMode ? "AUTO" : "MANUAL";
  doc["watchdog_tripped"] = watchdogTripped;
  doc["source"] = source;
  doc["ts"] = (uint32_t)(millis() / 1000);

  String payload;
  serializeJson(doc, payload);
  mqtt.publish(TOPIC_LED_STATE, payload.c_str(), true); // RETAINED state sync
  Serial.printf("[MQTT STATE] %s -> %s\n", TOPIC_LED_STATE, payload.c_str());
}

void setIrrigationLed(bool turnOn, const char* source, unsigned long customLimitMs = WATCHDOG_MAX_RUN_MS) {
  if (turnOn && watchdogTripped && strcmp(source, "RESET") != 0) {
    Serial.println("[C6 WATCHDOG] Perintah ditolak: sistem terkunci. Kirim 'RESET' atau tekan tombol GPIO 26.");
    return;
  }

  irrigationOn = turnOn;
  digitalWrite(PIN_LED_IRIGASI, irrigationOn ? HIGH : LOW);

  if (irrigationOn) {
    irrigationStartMs = millis();
    maxRunLimitMs = customLimitMs;
  }
  publishLedState(source);
}

void onMqttMessage(char* topic, byte* payload, unsigned int length) {
  String msg;
  msg.reserve(length + 1);
  for (unsigned int i = 0; i < length; i++) {
    msg += static_cast<char>(payload[i]);
  }
  msg.trim();
  Serial.printf("[MQTT RX] topic=%s payload=%s\n", topic, msg.c_str());

  String t(topic);
  if (t == TOPIC_LED_CMD) {
    String upper = msg;
    upper.toUpperCase();

    if (upper == "ON") {
      autoMode = false;
      watchdogTripped = false;
      digitalWrite(PIN_LED_ALERT, LOW);
      setIrrigationLed(true, "MQTT_EXPLORER_TEXT");
    } else if (upper == "OFF") {
      autoMode = false;
      setIrrigationLed(false, "MQTT_EXPLORER_TEXT");
    } else if (upper == "RESET") {
      watchdogTripped = false;
      digitalWrite(PIN_LED_ALERT, LOW);
      setIrrigationLed(false, "RESET");
    } else {
      JsonDocument doc;
      if (!deserializeJson(doc, msg)) {
        const char* cmd = doc["led"] | "";
        unsigned long durSec = doc["duration_s"] | 0;
        unsigned long limitMs = (durSec > 0) ? durSec * 1000UL : WATCHDOG_MAX_RUN_MS;
        if (strcasecmp(cmd, "ON") == 0) {
          autoMode = false;
          watchdogTripped = false;
          digitalWrite(PIN_LED_ALERT, LOW);
          setIrrigationLed(true, "MQTT_EXPLORER_JSON", limitMs);
        } else if (strcasecmp(cmd, "OFF") == 0) {
          autoMode = false;
          setIrrigationLed(false, "MQTT_EXPLORER_JSON");
        }
      }
    }
  } else if (t == TOPIC_MODE_CMD) {
    String upper = msg;
    upper.toUpperCase();
    if (upper == "AUTO") {
      autoMode = true;
      publishLedState("MODE_AUTO");
    } else if (upper == "MANUAL") {
      autoMode = false;
      publishLedState("MODE_MANUAL");
    }
  }
}

bool reconnectMqtt() {
  Serial.printf("[MQTT] Menghubungkan ke %s:%d (LWT=%s)... ", MQTT_HOST, MQTT_PORT, TOPIC_STATUS);
  // LWT: topik status dengan QoS 1, RETAINED = true, payload "offline"
  if (mqtt.connect(MQTT_CLIENT_ID, nullptr, nullptr, TOPIC_STATUS, 1, true, "offline")) {
    Serial.println("TERHUBUNG!");
    mqtt.publish(TOPIC_STATUS, "online", true); // RETAINED online
    mqtt.subscribe(TOPIC_LED_CMD, 1);
    mqtt.subscribe(TOPIC_MODE_CMD, 1);
    publishLedState("BOOT_SYNC");
    return true;
  }
  Serial.printf("GAGAL (rc=%d)\n", mqtt.state());
  return false;
}

float readSoilMoisturePercent() {
  int raw = analogRead(PIN_SOIL_ADC);
  // Pemetaan ADC 0..4095 -> 0..100%
  float pct = (raw / 4095.0f) * 100.0f;
  return roundf(pct * 10.0f) / 10.0f;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_SOIL_ADC, INPUT);
  pinMode(PIN_LED_IRIGASI, OUTPUT);
  pinMode(PIN_LED_ALERT, OUTPUT);
  pinMode(PIN_BTN_MODE, INPUT_PULLUP);
  digitalWrite(PIN_LED_IRIGASI, LOW);
  digitalWrite(PIN_LED_ALERT, LOW);
  analogReadResolution(12);

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("[WiFi] Menghubungkan");
  while (WiFi.status() != WL_CONNECTED) {
    delay(400);
    Serial.print(".");
  }
  Serial.printf("\n[WiFi] Terhubung! IP=%s\n", WiFi.localIP().toString().c_str());

  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setKeepAlive(MQTT_KEEPALIVE);
  mqtt.setCallback(onMqttMessage);
  reconnectMqtt();
}

void loop() {
  if (!mqtt.connected()) {
    unsigned long now = millis();
    if (now - lastReconnectAttemptMs >= 4000) {
      lastReconnectAttemptMs = now;
      reconnectMqtt();
    }
  } else {
    mqtt.loop();
  }

  // Tombol fisik GPIO 26: toggle mode AUTO/MANUAL & reset watchdog trip
  bool btn = digitalRead(PIN_BTN_MODE);
  if (lastButtonState == HIGH && btn == LOW) {
    delay(40);
    if (digitalRead(PIN_BTN_MODE) == LOW) {
      if (watchdogTripped) {
        watchdogTripped = false;
        digitalWrite(PIN_LED_ALERT, LOW);
        publishLedState("BTN_RESET");
      } else {
        autoMode = !autoMode;
        publishLedState("BTN_TOGGLE_MODE");
      }
    }
  }
  lastButtonState = btn;

  // Modifikasi C6 (1): Max-Run Safety Watchdog memutus LED Irigasi jika terlalu lama menyala
  if (irrigationOn && (millis() - irrigationStartMs >= maxRunLimitMs)) {
    watchdogTripped = true;
    digitalWrite(PIN_LED_ALERT, HIGH);
    setIrrigationLed(false, "C6_WATCHDOG_CUTOFF");
    mqtt.publish(
        TOPIC_ALERT,
        "{\"event\":\"C6_WATCHDOG_CUTOFF\",\"msg\":\"Durasi irigasi maksimum terlampaui; LED diputus aman.\"}",
        true);
    Serial.println("[C6 WATCHDOG] Batas durasi irigasi tercapai -> LED Irigasi OFF & Alert aktif!");
  }

  // Telemetri periodik & Modifikasi C6 (2): Kontrol Histeresis Otomatis pada mode AUTO
  unsigned long now = millis();
  if (now - lastTelemetryMs >= TELEMETRY_INTERVAL_MS) {
    lastTelemetryMs = now;
    float moisture = readSoilMoisturePercent();

    if (autoMode && !watchdogTripped) {
      if (!irrigationOn && moisture < MOISTURE_LOW_ON) {
        setIrrigationLed(true, "AUTO_HYSTERESIS_LOW");
      } else if (irrigationOn && moisture > MOISTURE_HIGH_OFF) {
        setIrrigationLed(false, "AUTO_HYSTERESIS_HIGH");
      }
    }

    if (mqtt.connected()) {
      JsonDocument doc;
      doc["node_id"] = "esp32_01";
      doc["soil_moisture"] = moisture;
      doc["led_irigasi"] = irrigationOn ? "ON" : "OFF";
      doc["mode"] = autoMode ? "AUTO" : "MANUAL";
      doc["watchdog_tripped"] = watchdogTripped;
      doc["rssi"] = WiFi.RSSI();

      String out;
      serializeJson(doc, out);
      mqtt.publish(TOPIC_TELEMETRY, out.c_str(), false);
      Serial.printf("[MQTT TX] %s => %s\n", TOPIC_TELEMETRY, out.c_str());
    }
  }
}
