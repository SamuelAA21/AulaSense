from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass, field
from typing import Any

from flask import Flask, jsonify, render_template, request
import paho.mqtt.client as mqtt


@dataclass
class LiveState:
    lock: threading.Lock = field(default_factory=threading.Lock)
    mqtt_connected: bool = False
    reading: dict[str, Any] | None = None
    received_at: float | None = None


app = Flask(__name__)
state = LiveState()

MQTT_HOST = os.getenv("MQTT_HOST", "mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "backend")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "")
TELEMETRY_TOPIC = os.getenv("MQTT_TOPIC", "aulasense/room1/telemetry")
CONTROL_TOPIC = os.getenv("MQTT_CONTROL_TOPIC", "aulasense/room1/control")


def _number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def build_recommendation(reading: dict[str, Any] | None, age_seconds: float | None) -> dict[str, Any]:
    if reading is None or age_seconds is None or age_seconds > 35:
        return {
            "state": "offline",
            "eyebrow": "Esperando al ESP32",
            "title": "Aún no hay una lectura reciente",
            "detail": "Comprueba que el dispositivo esté encendido y conectado al mismo Wi-Fi.",
            "ventilate": False,
            "low_light": False,
        }

    temperature = _number(reading.get("temperature_c"))
    humidity = _number(reading.get("humidity_pct"))
    illuminance = _number(reading.get("illuminance_lx"))

    hot = temperature is not None and temperature >= 27.0
    humid = humidity is not None and humidity >= 70.0
    ventilate = hot or humid
    low_light = illuminance is not None and illuminance < 300.0

    if ventilate and low_light:
        reason = "La humedad o la temperatura están altas y la iluminación es insuficiente."
        return {
            "state": "attention",
            "eyebrow": "Dos ajustes recomendados",
            "title": "Ventila y enciende una luz",
            "detail": reason,
            "ventilate": True,
            "low_light": True,
        }
    if ventilate:
        causes: list[str] = []
        if hot:
            causes.append("temperatura alta")
        if humid:
            causes.append("humedad alta")
        return {
            "state": "ventilate",
            "eyebrow": "Calidad del ambiente",
            "title": "Conviene ventilar el espacio",
            "detail": "Detectamos " + " y ".join(causes) + ". Abre una ventana durante unos minutos.",
            "ventilate": True,
            "low_light": False,
        }
    if low_light:
        return {
            "state": "light",
            "eyebrow": "Iluminación",
            "title": "Hace falta un poco más de luz",
            "detail": "La lectura está por debajo de 300 lx. Acerca una lámpara o abre la cortina.",
            "ventilate": False,
            "low_light": True,
        }
    return {
        "state": "good",
        "eyebrow": "Todo en equilibrio",
        "title": "El espacio está listo para estudiar",
        "detail": "Temperatura, humedad e iluminación se encuentran en rangos cómodos.",
        "ventilate": False,
        "low_light": False,
    }


def on_connect(client: mqtt.Client, userdata: Any, flags: Any, reason_code: Any, properties: Any) -> None:
    connected = not reason_code.is_failure
    with state.lock:
        state.mqtt_connected = connected
    if connected:
        client.subscribe(TELEMETRY_TOPIC, qos=0)
        print(f"[Dashboard] MQTT conectado; escuchando {TELEMETRY_TOPIC}", flush=True)
    else:
        print(f"[Dashboard] MQTT rechazado: {reason_code}", flush=True)


def on_disconnect(client: mqtt.Client, userdata: Any, disconnect_flags: Any, reason_code: Any, properties: Any) -> None:
    with state.lock:
        state.mqtt_connected = False
    print(f"[Dashboard] MQTT desconectado: {reason_code}", flush=True)


def on_message(client: mqtt.Client, userdata: Any, message: mqtt.MQTTMessage) -> None:
    try:
        payload = json.loads(message.payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        print("[Dashboard] Telemetría inválida ignorada", flush=True)
        return

    if not isinstance(payload, dict):
        return
    with state.lock:
        state.reading = payload
        state.received_at = time.time()


mqtt_client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="aulasense-dashboard",
    protocol=mqtt.MQTTv311,
)
mqtt_client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
mqtt_client.on_connect = on_connect
mqtt_client.on_disconnect = on_disconnect
mqtt_client.on_message = on_message
mqtt_client.reconnect_delay_set(min_delay=1, max_delay=15)
mqtt_client.connect_async(MQTT_HOST, MQTT_PORT, keepalive=30)
mqtt_client.loop_start()


@app.get("/")
def index() -> str:
    return render_template("index.html")


@app.get("/api/status")
def api_status():
    now = time.time()
    with state.lock:
        connected = state.mqtt_connected
        reading = dict(state.reading) if state.reading else None
        received_at = state.received_at
    age_seconds = round(now - received_at, 1) if received_at else None
    return jsonify(
        mqtt_connected=connected,
        reading=reading,
        age_seconds=age_seconds,
        recommendation=build_recommendation(reading, age_seconds),
        thresholds={"temperature_c": 27, "humidity_pct": 70, "illuminance_lx": 300},
    )


@app.post("/api/reminder")
def api_reminder():
    data = request.get_json(silent=True) or {}
    try:
        duration = int(data.get("duration_seconds", 45))
    except (TypeError, ValueError):
        duration = 45
    duration = max(10, min(duration, 300))

    payload = json.dumps(
        {"command": "break_reminder", "duration_seconds": duration},
        separators=(",", ":"),
    )
    info = mqtt_client.publish(CONTROL_TOPIC, payload, qos=0, retain=False)
    if info.rc != mqtt.MQTT_ERR_SUCCESS:
        return jsonify(ok=False, message="No fue posible enviar el recordatorio."), 503
    return jsonify(ok=True, message="Recordatorio enviado al LED.", duration_seconds=duration)


@app.get("/health")
def health():
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False)
