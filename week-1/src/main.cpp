/**
 * Perancangan Sistem Smart Lamp Berbasis ESP32 Menggunakan Sensor Suara
 * Terintegrasi LED dan Pushbutton
 * 
 * Program Studi S1 Informatika, Fakultas Teknik, Universitas Bengkulu
 * Laboratorium Jaringan Komputer & Sistem Tertanam
 */

#include <Arduino.h>
#include <ArduinoJson.h>
#include "config.h"

// Status Lampu & LED
bool lampOn = false;
bool statusLedActive = false;
unsigned long statusStartTime = 0;

// Logika Deteksi Tepukan (Double Clap)
int clapCount = 0;
unsigned long firstClapTime = 0;
unsigned long lastClapTime = 0;

// Struktur Debounce Independen untuk Tombol Aktif-LOW
struct DebouncedButton {
  uint8_t pin;
  int stableState;
  unsigned long lastEdgeTime;
  unsigned long debounceMs;
};

// Tombol CLAP (Pin 13) dan Tombol Manual / Mode Darurat (Pin 14)
DebouncedButton clapButton = {PIN_CLAP_SIM, HIGH, 0, BUTTON_DEBOUNCE};
DebouncedButton manualButton = {PIN_BUTTON, HIGH, 0, BUTTON_DEBOUNCE};
bool isEmergencyMode = false;

// Mode Demonstrasi Blocking vs Non-Blocking (Ceklis 3)
// Default: false (Non-Blocking dengan millis())
bool isBlockingMode = false;

// Tracking State Independen untuk Sensor Suara DO (Pin 27)
int lastMicState = LOW;
unsigned long lastMicDebounce = 0;

// Variabel Waktu Telemetri (Non-Blocking)
unsigned long previousTelemetryMillis = 0;
unsigned long telemetryInterval = INTERVAL_NORMAL; // Default 2000 ms

/**
 * Mengubah status lampu utama (LED Kuning di GPIO 26)
 */
void setLamp(bool state, const char *triggerSource) {
  lampOn = state;
  digitalWrite(PIN_LAMP, lampOn ? HIGH : LOW);

  Serial.println("--------------------------------------------------");
  Serial.printf(">> [LAMPU] Status: %s | Sumber: %s\n", lampOn ? "MENYALA (ON)" : "PADAM (OFF)", triggerSource);
  Serial.println("--------------------------------------------------");

  JsonDocument eventDoc;
  eventDoc["event"] = "lamp_toggle";
  eventDoc["lamp_status"] = lampOn ? "ON" : "OFF";
  eventDoc["trigger"] = triggerSource;
  eventDoc["timestamp_ms"] = millis();

  serializeJson(eventDoc, Serial);
  Serial.println();
}

/**
 * Menyalakan LED indikator status tepukan (LED Hijau di GPIO 25)
 */
void flashStatus() {
  digitalWrite(PIN_STATUS, HIGH);
  statusLedActive = true;
  statusStartTime = millis();
}

/**
 * Mematikan LED indikator status hijau setelah durasi kedip selesai
 */
void updateStatusLed() {
  if (statusLedActive && (millis() - statusStartTime >= STATUS_BLINK_MS)) {
    digitalWrite(PIN_STATUS, LOW);
    statusLedActive = false;
  }
}

/**
 * Fungsi Perekam Tepukan (Baik dari Tombol CLAP maupun Sensor Suara)
 * Memerlukan 2 tepukan dalam rentang waktu < 1.2 detik (Double Clap).
 */
void registerClap(const char *source) {
  unsigned long now = millis();

  // Jika tepukan sebelumnya sudah melewati batas jendela waktu, reset
  if (clapCount > 0 && (now - firstClapTime > CLAP_WINDOW_MS)) {
    clapCount = 0;
  }

  // Abaikan trigger ganda yang terlalu rapat (< CLAP_DEBOUNCE_MS) dari tepukan ke-1
  if (clapCount > 0 && (now - lastClapTime < CLAP_DEBOUNCE_MS)) {
    return;
  }

  lastClapTime = now;
  flashStatus(); // LED hijau langsung menyala

  clapCount++;

  if (clapCount == 1) {
    firstClapTime = now;
    int soundLevel = analogRead(PIN_SOUND_AO);

    Serial.println();
    Serial.printf(">> [CLAP 1] Tepukan 1 terdeteksi (%s)! Level: %d\n", source, soundLevel);
    Serial.println("   --> KLIK 1 KALI LAGI sekarang untuk menyalakan/mematikan lampu! <--");

    JsonDocument clapDoc;
    clapDoc["event"] = "clap_1";
    clapDoc["source"] = source;
    clapDoc["sound_analog"] = soundLevel;
    clapDoc["message"] = "Tepukan 1 diterima, menunggu tepukan ke-2";
    serializeJson(clapDoc, Serial);
    Serial.println();

  } else if (clapCount >= 2) {
    unsigned long intervalClap = now - firstClapTime;
    Serial.println();
    Serial.printf(">> [CLAP 2] DOUBLE CLAP BERHASIL (%s)! Selang waktu: %lu ms.\n", source, intervalClap);

    // Toggle status lampu utama
    setLamp(!lampOn, source);
    clapCount = 0;
  }
}

/**
 * Membaca tombol aktif-LOW dengan debounce pada kedua sisi transisi (tekan & lepas)
 * agar pantulan mekanik saat dilepas (release bounce) tidak memicu deteksi ganda.
 */
bool isButtonPressed(DebouncedButton &btn) {
  int reading = digitalRead(btn.pin);
  unsigned long now = millis();

  if (reading != btn.stableState && (now - btn.lastEdgeTime >= btn.debounceMs)) {
    btn.lastEdgeTime = now;
    btn.stableState = reading;
    if (btn.stableState == LOW) {
      return true;
    }
  }
  return false;
}

/**
 * Penanganan Tombol Simulasi Tepukan (CLAP Button Merah di GPIO 13)
 * Menggunakan deteksi tepi independen (bebas dari pengaruh pin sensor suara)
 */
void handleClapButton() {
  if (isButtonPressed(clapButton)) {
    registerClap("tombol_clap_merah");
  }
}

/**
 * Penanganan Sensor Suara Fisik (DO di GPIO 27)
 */
void handleMicrophoneDO() {
  int reading = digitalRead(PIN_SOUND_DO);
  unsigned long now = millis();

  // Terapkan debounce pada kedua transisi agar pantulan turun tidak memicu ulang
  if (reading != lastMicState && (now - lastMicDebounce >= CLAP_DEBOUNCE_MS)) {
    lastMicDebounce = now;
    lastMicState = reading;
    if (lastMicState == HIGH) {
      registerClap("sensor_suara_DO");
    }
  }
}

/**
 * Reset otomatis jika hanya 1 tepukan dan jendela waktu habis
 */
void handleClapTimeout() {
  if (clapCount == 1 && (millis() - firstClapTime > CLAP_WINDOW_MS)) {
    Serial.println(">> [CLAP INFO] Batas waktu habis (hanya 1 tepukan). Hitungan di-reset.");
    clapCount = 0;
  }
}

/**
 * Penanganan Tombol Manual / Mode Darurat (Tombol Biru di GPIO 14)
 * Memenuhi Ceklis 3 & Soal C6:
 * - Mengubah interval telemetri antara 2000 ms (Normal) dan 500 ms (Cepat)
 * - Berfungsi sebagai saklar manual lampu
 */
void handleManualButton() {
  if (isButtonPressed(manualButton)) {
    // Toggle mode interval (Soal C6)
    isEmergencyMode = !isEmergencyMode;
    telemetryInterval = isEmergencyMode ? INTERVAL_CEPAT : INTERVAL_NORMAL;

    // Toggle lampu manual
    setLamp(!lampOn, "tombol_manual_biru");

    Serial.printf(">> [MODE TELEMETRI] Beralih ke: %s (%lu ms)\n",
                  isEmergencyMode ? "CEPAT / DARURAT" : "NORMAL", telemetryInterval);

    JsonDocument btnDoc;
    btnDoc["event"] = "button_mode_changed";
    btnDoc["mode"] = isEmergencyMode ? "DARURAT" : "NORMAL";
    btnDoc["interval_ms"] = telemetryInterval;
    serializeJson(btnDoc, Serial);
    Serial.println();
  }
}

/**
 * Pengiriman Telemetri Periodik (JSON Valid via ArduinoJson)
 * Memenuhi Ceklis 2 & Soal C5
 */
void sendPeriodicTelemetry() {
  int soundLevel = analogRead(PIN_SOUND_AO);

  JsonDocument doc;
  doc["system"] = "SmartLamp_ESP32";
  doc["lamp_status"] = lampOn ? "ON" : "OFF";
  doc["sound_level"] = soundLevel;
  doc["mode"] = isEmergencyMode ? "DARURAT" : "NORMAL";
  doc["execution_mode"] = isBlockingMode ? "BLOCKING" : "NON-BLOCKING";
  doc["interval_ms"] = telemetryInterval;
  doc["uptime_ms"] = millis();

  serializeJson(doc, Serial);
  Serial.println();
}

/**
 * Mengganti mode eksekusi antara Blocking (delay) dan Non-Blocking (millis)
 * untuk demonstrasi Ceklis 3 di Serial Monitor.
 */
void setExecutionMode(bool blocking) {
  isBlockingMode = blocking;
  previousTelemetryMillis = millis();

  Serial.println("==================================================");
  Serial.printf(">> [EXECUTION MODE] Beralih ke: %s\n",
                isBlockingMode ? "BLOCKING (delay)" : "NON-BLOCKING (millis)");
  if (isBlockingMode) {
    Serial.println("   PERHATIAN: CPU diblokir delay() selama interval telemetri.");
    Serial.println("   Tekan tombol saat jeda -> respons akan macet/terlewat.");
  } else {
    Serial.println("   CPU berjalan bebas dengan millis() -> tombol responsif seketika.");
  }
  Serial.println("==================================================");

  JsonDocument modeDoc;
  modeDoc["event"] = "execution_mode_changed";
  modeDoc["execution_mode"] = isBlockingMode ? "BLOCKING" : "NON-BLOCKING";
  modeDoc["interval_ms"] = telemetryInterval;
  serializeJson(modeDoc, Serial);
  Serial.println();
}

/**
 * Memproses perintah teks dari Serial Monitor:
 * - 'B' atau 'blocking'     -> Aktifkan mode BLOCKING (Ceklis 3)
 * - 'N' atau 'nonblocking'  -> Aktifkan mode NON-BLOCKING (Default)
 */
void processSerialCommand(String cmd) {
  cmd.trim();
  cmd.toLowerCase();
  if (cmd.length() == 0) return;

  if (cmd == "b" || cmd == "blocking") {
    setExecutionMode(true);
  } else if (cmd == "n" || cmd == "nonblocking" || cmd == "non-blocking") {
    setExecutionMode(false);
  } else if (cmd == "h" || cmd == "help" || cmd == "?") {
    Serial.println(">> [PERINTAH SERIAL] Ketik 'B' (Blocking) atau 'N' (Non-Blocking).");
  }
}

void handleSerialCommand() {
  static char cmdBuf[24];
  static uint8_t cmdLen = 0;
  static unsigned long lastCharTime = 0;

  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    lastCharTime = millis();

    if (c == '\n' || c == '\r') {
      if (cmdLen > 0) {
        cmdBuf[cmdLen] = '\0';
        processSerialCommand(String(cmdBuf));
        cmdLen = 0;
      }
    } else if (cmdLen < sizeof(cmdBuf) - 1) {
      cmdBuf[cmdLen++] = c;
    }
  }

  // Dukungan apabila pengirim tidak menyertakan karakter newline
  if (cmdLen > 0 && (millis() - lastCharTime >= 50)) {
    cmdBuf[cmdLen] = '\0';
    processSerialCommand(String(cmdBuf));
    cmdLen = 0;
  }
}

void setup() {
  Serial.begin(115200);

  // Konfigurasi pin input & output
  pinMode(PIN_SOUND_DO, INPUT);
  pinMode(PIN_SOUND_AO, INPUT);
  pinMode(PIN_LAMP, OUTPUT);
  pinMode(PIN_STATUS, OUTPUT);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  pinMode(PIN_CLAP_SIM, INPUT_PULLUP);

  digitalWrite(PIN_LAMP, LOW);
  digitalWrite(PIN_STATUS, LOW);

  Serial.println("==========================================================");
  Serial.println(" Perancangan Sistem Smart Lamp Berbasis ESP32 (Sensor Suara)");
  Serial.println(" Terintegrasi: Sensor Suara KY-038 + LED Lampu + Tombol");
  Serial.println(" 1. Klik tombol merah 'CLAP' 2 KALI CEPAT untuk nyalakan lampu.");
  Serial.println(" 2. Klik tombol biru untuk saklar manual & ubah interval (C6).");
  Serial.println(" 3. Ketik 'B' (Blocking) / 'N' (Non-Blocking) di Serial (Ceklis 3).");
  Serial.println(" Output Telemetri: JSON Valid (ArduinoJson)");
  Serial.println("==========================================================");
}

void loop() {
  // 0. Periksa perintah pergantian mode eksekusi dari Serial Monitor
  handleSerialCommand();

  // 1. Tangani input tombol & sensor
  handleClapButton();
  handleMicrophoneDO();
  handleClapTimeout();
  handleManualButton();
  updateStatusLed();

  // Mode Demonstrasi BLOCKING (Ceklis 3): menggunakan delay() yang memblokir CPU
  if (isBlockingMode) {
    sendPeriodicTelemetry();
    delay(telemetryInterval);
    return;
  }

  // Mode NON-BLOCKING (Default): mengirim telemetri periodik menggunakan millis()
  unsigned long currentMillis = millis();
  if (currentMillis - previousTelemetryMillis >= telemetryInterval) {
    previousTelemetryMillis = currentMillis;
    sendPeriodicTelemetry();
  }
}
