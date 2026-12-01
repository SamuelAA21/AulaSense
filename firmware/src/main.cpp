// ============================================================
// AulaSense IoT – main.cpp
// Sistema de monitorización ambiental con ESP32.
//
// Modo de compilación (platformio.ini):
//   pio run -e wokwi     -> Simulación: DHT22 + LDR + LED RGB
//   pio run -e hardware  -> Físico:     DHT22 + LDR + LED RGB
//
// Contrato MQTT (no modificar sin actualizar backend/app.py):
//   Tópico : aulasense/room1/telemetry
//   Campos : device_id, room_id, ts_ms,
//             temperature_c, humidity_pct, illuminance_lx
//   En simulación se añade adicionalmente: sim_lux = true
// ============================================================

#include <Arduino.h>
#include <time.h>
#include <math.h>
#include <ArduinoJson.h>

#include "configuration.h"
#include "status_led.h"
#include "sensor_manager.h"
#include "connectivity_manager.h"

SensorManager       sensors;
ConnectivityManager connectivity;
unsigned long       lastSample = 0;
bool                breakReminderActive = false;
unsigned long       breakReminderStarted = 0;
unsigned long       breakReminderDuration = 0;

// ----------------------------------------------------------------
// Recibe órdenes locales de la interfaz. El recordatorio parpadea
// en amarillo sin detener la lectura ni la publicación de sensores.
// ----------------------------------------------------------------
static void onMqttMessage(char* topic, byte* payload, unsigned int length) {
  if (strcmp(topic, MQTT_CONTROL_TOPIC) != 0 || length == 0 || length >= 256) return;

  char message[256];
  memcpy(message, payload, length);
  message[length] = '\0';

  JsonDocument doc;
  if (deserializeJson(doc, message) != DeserializationError::Ok) {
    Serial.println("[Control] JSON inválido.");
    return;
  }

  const char* command = doc["command"] | "";
  if (strcmp(command, "break_reminder") != 0) return;

  int seconds = doc["duration_seconds"] | 45;
  seconds = constrain(seconds, 10, 300);
  breakReminderStarted = millis();
  breakReminderDuration = static_cast<unsigned long>(seconds) * 1000UL;
  breakReminderActive = true;
  Serial.printf("[Control] Recordatorio de descanso: %d s.\n", seconds);
}

static void updateBreakReminder() {
  if (!breakReminderActive) return;

  const unsigned long elapsed = millis() - breakReminderStarted;
  if (elapsed >= breakReminderDuration) {
    breakReminderActive = false;
    ledSetState(connectivity.isMqttConnected() ? SystemState::OPERATIONAL : SystemState::ERROR);
    Serial.println("[Control] Recordatorio finalizado.");
    return;
  }

  ledSetState(((elapsed / 500UL) % 2UL) == 0UL ? SystemState::REMINDER : SystemState::OFF);
}

// ----------------------------------------------------------------
// Marca de tiempo UTC en milisegundos (NTP); 0 si no sincronizado.
// ----------------------------------------------------------------
static long long currentEpochMs() {
  time_t now = time(nullptr);
  if (now < 1704067200L) return 0LL; // NTP aún no sincronizado
  return static_cast<long long>(now) * 1000LL;
}

// ----------------------------------------------------------------
// Publica una lectura JSON por MQTT.
// Conserva los mismos campos que el backend Python espera.
// ----------------------------------------------------------------
static void publishReading() {
  SensorReading r = sensors.read();
  if (!r.valid) {
    Serial.println("[Publish] Lectura inválida; ciclo omitido.");
    ledSetState(SystemState::ERROR);
    return;
  }

  JsonDocument doc;
  doc["device_id"]      = DEVICE_ID;
  doc["room_id"]        = ROOM_ID;
  doc["ts_ms"]          = currentEpochMs();
  doc["temperature_c"]  = r.temperature_c;
  doc["humidity_pct"]   = r.humidity_pct;
  doc["illuminance_lx"] = r.illuminance_lx;

#ifdef WOKWI_SIMULATION
  // Identifica explícitamente que el valor de lux es simulado (LDR analógico).
  // El backend lo acepta sin cambios; este campo adicional es informativo.
  doc["sim_lux"] = true;
#endif

  char payload[300];
  size_t n = serializeJson(doc, payload, sizeof(payload));
  if (n == 0 || n >= sizeof(payload)) {
    Serial.println("[Publish] Error serializando JSON.");
    return;
  }

  if (connectivity.publish(MQTT_TOPIC, payload)) {
    Serial.printf("[Publish] OK: %s\n", payload);
    if (!breakReminderActive) ledSetState(SystemState::OPERATIONAL);
  } else {
    Serial.println("[Publish] Error publicando MQTT.");
    ledSetState(SystemState::ERROR);
  }
}

// ----------------------------------------------------------------
// setup()
// ----------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  delay(500);

  ledInit();
  ledSetState(SystemState::CONNECTING);

#ifdef WOKWI_SIMULATION
  Serial.println("=== AulaSense IoT [MODO SIMULACION WOKWI] ===");
#else
  Serial.println("=== AulaSense IoT [MODO HARDWARE FISICO] ===");
#endif

  if (!sensors.init()) {
    Serial.println("[Setup] Fallo de inicialización de sensores.");
    ledSetState(SystemState::ERROR);
    // No bloqueamos el sistema: seguimos intentando conectividad.
  }

  connectivity.setMessageCallback(onMqttMessage);
  connectivity.connectWiFi();
  connectivity.connectMqtt();
}

// ----------------------------------------------------------------
// loop()
// ----------------------------------------------------------------
void loop() {
  if (!connectivity.isWiFiConnected())  connectivity.connectWiFi();
  if (!connectivity.isMqttConnected())  connectivity.connectMqtt();
  connectivity.loop();
  updateBreakReminder();

  if (millis() - lastSample >= SAMPLE_INTERVAL_MS) {
    lastSample = millis();
    if (connectivity.isMqttConnected()) {
      publishReading();
    } else {
      Serial.println("[Loop] MQTT no disponible; lectura no publicada.");
      ledSetState(SystemState::ERROR);
    }
  }

  delay(10);
}
