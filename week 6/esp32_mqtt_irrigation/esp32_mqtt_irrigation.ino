#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

// Sketch Arduino IDE mandiri untuk Praktikum Minggu 6 (Lab-4): MQTT Explorer + C6 Watchdog
#define WIFI_SSID               "Wokwi-GUEST"
#define WIFI_PASSWORD           ""
#define MQTT_HOST               "broker.hivemq.com"
#define MQTT_PORT               1883
#define MQTT_CLIENT_ID          "esp32_unib_irigasi_01"
#define MQTT_KEEPALIVE          10

#define TOPIC_STATUS            "unib/iot/irigasi/esp32_01/status"
#define TOPIC_TELEMETRY         "unib/iot/irigasi/esp32_01/telemetry"
#define TOPIC_LED_CMD           "unib/iot/irigasi/esp32_01/led/cmd"
#define TOPIC_LED_STATE         "unib/iot/irigasi/esp32_01/led/state"
#define TOPIC_MODE_CMD          "unib/iot/irigasi/esp32_01/mode/cmd"
#define TOPIC_ALERT             "unib/iot/irigasi/esp32_01/alert"

#define PIN_SOIL_ADC            34
#define PIN_LED_IRIGASI         4
#define PIN_LED_ALERT           18
#define PIN_BTN_MODE            26

#define TELEMETRY_INTERVAL_MS   3000
#define WATCHDOG_MAX_RUN_MS     25000UL
#define MOISTURE_LOW_ON         35.0f
#define MOISTURE_HIGH_OFF       60.0f

WiFiClient espClient;
PubSubClient mqtt(espClient);

bool irrigationOn = false;
bool autoMode = false;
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
  mqtt.publish(TOPIC_LED_STATE, payload.c_str(), true);
}

void setIrrigationLed(bool turnOn, const char* source, unsigned long customLimitMs = WATCHDOG_MAX_RUN_MS) {
  if (turnOn && watchdogTripped && strcmp(source, "RESET") != 0) return;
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
  for (unsigned int i = 0; i < length; i++) msg += static_cast<char>(payload[i]);
  msg.trim();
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
  if (mqtt.connect(MQTT_CLIENT_ID, nullptr, nullptr, TOPIC_STATUS, 1, true, "offline")) {
    mqtt.publish(TOPIC_STATUS, "online", true);
    mqtt.subscribe(TOPIC_LED_CMD, 1);
    mqtt.subscribe(TOPIC_MODE_CMD, 1);
    publishLedState("BOOT_SYNC");
    return true;
  }
  return false;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_SOIL_ADC, INPUT);
  pinMode(PIN_LED_IRIGASI, OUTPUT);
  pinMode(PIN_LED_ALERT, OUTPUT);
  pinMode(PIN_BTN_MODE, INPUT_PULLUP);
  analogReadResolution(12);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) delay(400);
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setKeepAlive(MQTT_KEEPALIVE);
  mqtt.setCallback(onMqttMessage);
  reconnectMqtt();
}

void loop() {
  if (!mqtt.connected()) {
    if (millis() - lastReconnectAttemptMs >= 4000) {
      lastReconnectAttemptMs = millis();
      reconnectMqtt();
    }
  } else {
    mqtt.loop();
  }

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

  if (irrigationOn && (millis() - irrigationStartMs >= maxRunLimitMs)) {
    watchdogTripped = true;
    digitalWrite(PIN_LED_ALERT, HIGH);
    setIrrigationLed(false, "C6_WATCHDOG_CUTOFF");
    mqtt.publish(TOPIC_ALERT, "{\"event\":\"C6_WATCHDOG_CUTOFF\"}", true);
  }

  if (millis() - lastTelemetryMs >= TELEMETRY_INTERVAL_MS) {
    lastTelemetryMs = millis();
    float moisture = roundf((analogRead(PIN_SOIL_ADC) / 4095.0f) * 100.0f * 10.0f) / 10.0f;
    if (autoMode && !watchdogTripped) {
      if (!irrigationOn && moisture < MOISTURE_LOW_ON) setIrrigationLed(true, "AUTO_HYSTERESIS_LOW");
      else if (irrigationOn && moisture > MOISTURE_HIGH_OFF) setIrrigationLed(false, "AUTO_HYSTERESIS_HIGH");
    }
    if (mqtt.connected()) {
      JsonDocument doc;
      doc["node_id"] = "esp32_01";
      doc["soil_moisture"] = moisture;
      doc["led_irigasi"] = irrigationOn ? "ON" : "OFF";
      doc["mode"] = autoMode ? "AUTO" : "MANUAL";
      doc["watchdog_tripped"] = watchdogTripped;
      String out;
      serializeJson(doc, out);
      mqtt.publish(TOPIC_TELEMETRY, out.c_str(), false);
    }
  }
}
