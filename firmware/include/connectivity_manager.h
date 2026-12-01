// ============================================================
// AulaSense IoT – connectivity_manager.h
// Gestión de Wi-Fi y MQTT con actualización del LED de estado.
// ============================================================
#pragma once

#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include "configuration.h"
#include "status_led.h"
#include "secrets.h"

class ConnectivityManager {
public:
  ConnectivityManager() : _mqtt(_wifiClient) {}

  void setMessageCallback(void (*callback)(char*, byte*, unsigned int)) {
    _mqtt.setCallback(callback);
  }

  void connectWiFi() {
    if (WiFi.status() == WL_CONNECTED) return;
    ledSetState(SystemState::CONNECTING);
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    Serial.printf("[WiFi] Conectando a: %s\n", WIFI_SSID);
    unsigned long start = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - start < 20000) {
      delay(500); Serial.print('.');
    }
    Serial.println();
    if (WiFi.status() == WL_CONNECTED) {
      Serial.printf("[WiFi] Conectado. IP: %s\n", WiFi.localIP().toString().c_str());
      configTime(0, 0, "pool.ntp.org", "time.google.com");
    } else {
      Serial.println("[WiFi] No fue posible conectar.");
      ledSetState(SystemState::ERROR);
    }
  }

  void connectMqtt() {
    if (_mqtt.connected() || WiFi.status() != WL_CONNECTED) return;
    ledSetState(SystemState::CONNECTING);
    _mqtt.setServer(MQTT_HOST, MQTT_PORT);
    int attempts = 0;
    while (!_mqtt.connected() && WiFi.status() == WL_CONNECTED && attempts < 5) {
      Serial.print("[MQTT] Conectando... ");
      if (_mqtt.connect(DEVICE_ID, MQTT_USERNAME, MQTT_PASSWORD)) {
        Serial.println("conectado.");
        if (_mqtt.subscribe(MQTT_CONTROL_TOPIC)) {
          Serial.printf("[MQTT] Suscrito a: %s\n", MQTT_CONTROL_TOPIC);
        } else {
          Serial.println("[MQTT] No fue posible suscribirse al control.");
        }
        ledSetState(SystemState::OPERATIONAL);
      } else {
        Serial.printf("falló rc=%d; reintento en 3 s\n", _mqtt.state());
        ledSetState(SystemState::ERROR);
        delay(3000);
        attempts++;
      }
    }
  }

  void loop() { _mqtt.loop(); }

  bool isWiFiConnected()  const { return WiFi.status() == WL_CONNECTED; }
  bool isMqttConnected() { return _mqtt.connected(); }

  bool publish(const char* topic, const char* payload) {
    return _mqtt.publish(topic, payload, false);
  }

private:
  WiFiClient   _wifiClient;
  PubSubClient _mqtt;
};
