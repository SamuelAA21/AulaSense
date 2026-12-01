// ============================================================
// AulaSense IoT – status_led.h
// Control del LED RGB como indicador de estado del sistema.
// ============================================================
#pragma once
#include <Arduino.h>
#include "configuration.h"

// Estados disponibles del sistema
enum class SystemState {
  CONNECTING,  // Azul  – conectando a Wi-Fi o MQTT
  OPERATIONAL, // Verde – conectado y publicando correctamente
  REMINDER,    // Amarillo – descanso recomendado
  ERROR,       // Rojo  – error crítico (sensor, inicialización)
  OFF          // Apagado
};

// Inicializa los GPIOs del LED RGB
inline void ledInit() {
  pinMode(LED_R_PIN, OUTPUT);
  pinMode(LED_G_PIN, OUTPUT);
  pinMode(LED_B_PIN, OUTPUT);
  digitalWrite(LED_R_PIN, LOW);
  digitalWrite(LED_G_PIN, LOW);
  digitalWrite(LED_B_PIN, LOW);
}

// Establece el color del LED (cátodo común: HIGH = encendido)
inline void ledSetRaw(bool r, bool g, bool b) {
  digitalWrite(LED_R_PIN, r ? HIGH : LOW);
  digitalWrite(LED_G_PIN, g ? HIGH : LOW);
  digitalWrite(LED_B_PIN, b ? HIGH : LOW);
}

// Aplica el estado visual del sistema
inline void ledSetState(SystemState state) {
  switch (state) {
    case SystemState::CONNECTING:   ledSetRaw(false, false, true);  break; // Azul
    case SystemState::OPERATIONAL:  ledSetRaw(false, true,  false); break; // Verde
    case SystemState::REMINDER:     ledSetRaw(true,  true,  false); break; // Amarillo
    case SystemState::ERROR:        ledSetRaw(true,  false, false); break; // Rojo
    case SystemState::OFF:          ledSetRaw(false, false, false); break; // Apagado
  }
}
