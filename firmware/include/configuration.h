// ============================================================
// AulaSense IoT – configuration.h
// Selección del modo de funcionamiento y pines del hardware.
// ============================================================
#pragma once

// --- Pines de sensores ---
#define DHT_PIN      4       // DHT22 DATA
#define DHT_TYPE     DHT22

#define LDR_PIN      34      // Punto medio del divisor LDR + 10kΩ

// --- Pines del LED RGB (cátodo común) ---
#define LED_R_PIN    25
#define LED_G_PIN    26
#define LED_B_PIN    27

// --- MQTT ---
static const char* DEVICE_ID         = "aulasense-esp32-01";
static const char* ROOM_ID           = "room1";
static const char* MQTT_TOPIC        = "aulasense/room1/telemetry";
static const char* MQTT_CONTROL_TOPIC = "aulasense/room1/control";
static const unsigned long SAMPLE_INTERVAL_MS = 10000UL;

// --- Modo de compilación ---
// WOKWI_SIMULATION se define desde platformio.ini [env:wokwi]
// Si no está definido, se compila para hardware físico.
#ifdef WOKWI_SIMULATION
  static const bool SIM_MODE = true;
#else
  static const bool SIM_MODE = false;
#endif
