#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <WebSocketsClient.h>
#include "config.h"

WebSocketsClient webSocket;
bool pumpState = false;
unsigned long lastTelemetryMs = 0;

void sendWsAck(const char* cmdId, const char* stateStr, const char* source) {
  JsonDocument ackDoc;
  ackDoc["type"] = "ack";
  ackDoc["cmd_id"] = cmdId;
  ackDoc["node_id"] = NODE_ID;
  ackDoc["pump_state"] = stateStr;
  ackDoc["source"] = source;
  ackDoc["timestamp"] = (uint32_t)(millis() / 1000);

  String payload;
  serializeJson(ackDoc, payload);
  webSocket.sendTXT(payload);
  Serial.printf("[WS-ACK] %s\n", payload.c_str());
}

void onWebSocketEvent(WStype_t type, uint8_t* payload, size_t length) {
  switch (type) {
    case WStype_CONNECTED:
      Serial.printf("[WS] Terhubung ke ws://%s:%d/ws/device/%s (HTTP 101)\n",
                    SERVER_HOST, SERVER_PORT, NODE_ID);
      break;

    case WStype_DISCONNECTED:
      Serial.println("[WS] Terputus dari server WebSocket.");
      break;

    case WStype_TEXT: {
      JsonDocument doc;
      DeserializationError err = deserializeJson(doc, payload, length);
      if (err) {
        Serial.printf("[WS] JSON error: %s\n", err.c_str());
        return;
      }

      const char* msgType = doc["type"] | "";
      if (strcmp(msgType, "ws_push") == 0) {
        const char* cmd = doc["command"] | "OFF";
        const char* cmdId = doc["cmd_id"] | "unknown";
        const char* reason = doc["reason"] | "REMOTE";

        pumpState = (strcmp(cmd, "ON") == 0);
        digitalWrite(PIN_RELAY_PUMP, pumpState ? HIGH : LOW);
        digitalWrite(PIN_LED_GUARD, (strcmp(reason, "WATER_LEVEL_CRITICAL") == 0) ? HIGH : LOW);

        Serial.printf("[WS-PUSH] cmd_id=%s command=%s reason=%s -> Relay %s\n",
                      cmdId, cmd, reason, pumpState ? "ON" : "OFF");

        sendWsAck(cmdId, pumpState ? "ON" : "OFF", NODE_ID);
      }
      break;
    }

    default:
      break;
  }
}

void postTelemetry(float waterLevel, float temp, float hum, float soilMoisture) {
  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;
  String url = String("http://") + SERVER_HOST + ":" + SERVER_PORT + "/api/v1/telemetry";
  http.begin(url);
  http.addHeader("Content-Type", "application/json");

  JsonDocument doc;
  doc["node_id"] = NODE_ID;
  doc["temp"] = temp;
  doc["hum"] = hum;
  doc["water_level"] = waterLevel;
  doc["soil_moisture"] = soilMoisture;
  doc["pump_state"] = pumpState ? "ON" : "OFF";
  doc["timestamp"] = (uint32_t)(millis() / 1000);

  String body;
  serializeJson(doc, body);
  int httpCode = http.POST(body);
  Serial.printf("[HTTP POST] code=%d water_level=%.1f cm pump=%s\n",
                httpCode, waterLevel, pumpState ? "ON" : "OFF");
  http.end();
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_POT_LEVEL, INPUT);
  pinMode(PIN_RELAY_PUMP, OUTPUT);
  pinMode(PIN_LED_GUARD, OUTPUT);
  digitalWrite(PIN_RELAY_PUMP, LOW);
  digitalWrite(PIN_LED_GUARD, LOW);
  analogReadResolution(12);

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("[WiFi] Menghubungkan");
  while (WiFi.status() != WL_CONNECTED) {
    delay(400);
    Serial.print(".");
  }
  Serial.printf("\n[WiFi] Terhubung! IP=%s\n", WiFi.localIP().toString().c_str());

  String wsPath = String("/ws/device/") + NODE_ID;
  webSocket.begin(SERVER_HOST, SERVER_PORT, wsPath);
  webSocket.onEvent(onWebSocketEvent);
  webSocket.setReconnectInterval(2000);
}

void loop() {
  webSocket.loop();

  unsigned long now = millis();
  if (now - lastTelemetryMs >= TELEMETRY_INTERVAL_MS) {
    lastTelemetryMs = now;
    int rawAdc = analogRead(PIN_POT_LEVEL);
    float waterLevel = roundf((rawAdc / 4095.0f) * 110.0f * 10.0f) / 10.0f;
    float temp = roundf((26.0f + (rawAdc / 4095.0f) * 6.0f) * 100.0f) / 100.0f;
    float hum = roundf((65.0f + (rawAdc / 4095.0f) * 25.0f) * 10.0f) / 10.0f;
    float soilMoisture = roundf((rawAdc / 4095.0f) * 100.0f * 10.0f) / 10.0f;

    if (waterLevel >= FLOOD_THRESHOLD_CM) {
      digitalWrite(PIN_LED_GUARD, HIGH);
    } else {
      digitalWrite(PIN_LED_GUARD, LOW);
    }

    postTelemetry(waterLevel, temp, hum, soilMoisture);
  }
}
