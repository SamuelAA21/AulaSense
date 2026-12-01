"""Paho MQTT adapter that forwards messages to the application use case."""

from __future__ import annotations

import json
import logging
import time
from typing import Callable

import paho.mqtt.client as mqtt

from aulasense.domain.models import TelemetryReading
from aulasense.infrastructure.config import Settings


class MqttSubscriber:
    def __init__(self, settings: Settings, process_reading: Callable[[TelemetryReading], object]) -> None:
        self._settings = settings
        self._process_reading = process_reading
        self._logger = logging.getLogger(self.__class__.__name__)
        self._client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=settings.mqtt_client_id,
        )
        if settings.mqtt_username:
            self._client.username_pw_set(settings.mqtt_username, settings.mqtt_password)
        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message

    def _on_connect(self, client, userdata, connect_flags, reason_code, properties) -> None:
        if reason_code == 0:
            self._logger.info("MQTT conectado; suscripción a %s", self._settings.mqtt_topic)
            client.subscribe(self._settings.mqtt_topic, qos=1)
        else:
            self._logger.error("Conexión MQTT rechazada: %s", reason_code)

    def _on_message(self, client, userdata, message) -> None:
        try:
            payload = json.loads(message.payload.decode("utf-8"))
            reading = TelemetryReading.from_payload(payload)
            self._process_reading(reading)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            self._logger.warning("Mensaje MQTT inválido en %s: %s", message.topic, exc)
        except Exception:
            self._logger.exception("Error procesando el mensaje recibido en %s", message.topic)

    def run_forever(self) -> None:
        while True:
            try:
                self._logger.info(
                    "Conectando a MQTT %s:%s (client_id=%s)",
                    self._settings.mqtt_host,
                    self._settings.mqtt_port,
                    self._settings.mqtt_client_id,
                )
                self._client.connect(self._settings.mqtt_host, self._settings.mqtt_port, keepalive=60)
                self._client.loop_forever(retry_first_connection=True)
            except KeyboardInterrupt:
                self._logger.info("Cierre solicitado.")
                break
            except Exception:
                self._logger.exception(
                    "Broker MQTT no disponible; reintento en %.1f s",
                    self._settings.reconnect_delay_seconds,
                )
                time.sleep(self._settings.reconnect_delay_seconds)
        self._client.disconnect()
