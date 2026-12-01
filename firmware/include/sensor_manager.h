// ============================================================
// AulaSense IoT – sensor_manager.h
// Lectura de sensores según el modo de compilación.
//
// Modo físico (default):  DHT22 + LDR analógico (GPIO 34)
// Modo simulación (Wokwi): DHT22 + LDR analógico (GPIO 34)
//
// El campo 'illuminance_lx' conserva el mismo nombre en ambos
// modos para no romper el contrato con el backend Python.
// En simulación el valor es ADC normalizado (0-10000 lx equiv.),
// NO una medición calibrada. Se identifica con el campo
// 'sim_lux' = true en el JSON publicado solo cuando WOKWI_SIMULATION.
// ============================================================
#pragma once

#include <Arduino.h>
#include <DHT.h>
#include "configuration.h"

struct SensorReading {
  float temperature_c;
  float humidity_pct;
  float illuminance_lx;
  bool  valid;
};

class SensorManager {
public:
  bool init() {
    _dht.begin();
    pinMode(LDR_PIN, INPUT);
    analogReadResolution(12); // 0-4095 en ESP32

#ifdef WOKWI_SIMULATION
    Serial.println("[SensorManager] Modo SIMULACION: DHT22 + LDR (GPIO 34)");
#else
    Serial.println("[SensorManager] Modo FISICO: DHT22 + LDR (GPIO 34)");
#endif

    _initialized = true;
    return _initialized;
  }

  SensorReading read() {
    SensorReading r;
    r.temperature_c   = _dht.readTemperature();
    r.humidity_pct    = _dht.readHumidity();

    // Divisor físico: 3.3V -> LDR -> GPIO34 -> 10kΩ -> GND.
    // Convierte ADC (0-4095) a un rango orientativo de 0-10000 lx.
    int raw = analogRead(LDR_PIN);
    r.illuminance_lx = (raw / 4095.0f) * 10000.0f;

    r.valid = isfinite(r.temperature_c)
           && isfinite(r.humidity_pct)
           && isfinite(r.illuminance_lx)
           && r.illuminance_lx >= 0.0f;
    return r;
  }

  bool isInitialized() const { return _initialized; }

private:
  DHT _dht{DHT_PIN, DHT_TYPE};
  bool _initialized = false;
};
