"""Environment-based runtime configuration."""

from __future__ import annotations

import math
import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    mqtt_host: str
    mqtt_port: int
    mqtt_username: str
    mqtt_password: str
    mqtt_topic: str
    mqtt_client_id: str
    influx_url: str
    influx_token: str
    influx_org: str
    influx_bucket: str
    anomaly_window: int
    anomaly_min_valid: int
    anomaly_z_threshold: float
    mad_floors: dict[str, float]
    reconnect_delay_seconds: float

    @classmethod
    def from_environment(cls) -> "Settings":
        settings = cls(
            mqtt_host=os.getenv("MQTT_HOST", "localhost"),
            mqtt_port=int(os.getenv("MQTT_PORT", "1883")),
            mqtt_username=os.getenv("MQTT_USERNAME", "backend"),
            mqtt_password=os.getenv("MQTT_PASSWORD", ""),
            mqtt_topic=os.getenv("MQTT_TOPIC", "aulasense/room1/telemetry"),
            mqtt_client_id=os.getenv("MQTT_CLIENT_ID", "aulasense-processor"),
            influx_url=os.getenv("INFLUX_URL", "http://localhost:8086"),
            influx_token=os.getenv("INFLUX_TOKEN", ""),
            influx_org=os.getenv("INFLUX_ORG", "aulasense"),
            influx_bucket=os.getenv("INFLUX_BUCKET", "aulasense"),
            anomaly_window=int(os.getenv("ANOMALY_WINDOW", "60")),
            anomaly_min_valid=int(os.getenv("ANOMALY_MIN_VALID", "50")),
            anomaly_z_threshold=float(os.getenv("ANOMALY_Z_THRESHOLD", "5.0")),
            mad_floors={
                "temperature_c": float(os.getenv("MAD_FLOOR_TEMPERATURE_C", "0.2")),
                "humidity_pct": float(os.getenv("MAD_FLOOR_HUMIDITY_PCT", "1.0")),
                "illuminance_lx": float(os.getenv("MAD_FLOOR_ILLUMINANCE_LX", "5.0")),
            },
            reconnect_delay_seconds=float(os.getenv("MQTT_RECONNECT_DELAY_SECONDS", "5")),
        )
        settings.validate()
        return settings

    def validate(self) -> None:
        if not self.influx_url.strip():
            raise ValueError("INFLUX_URL está vacío. Revisa infra/.env.")
        if not self.influx_token.strip() or any(marker in self.influx_token.upper() for marker in ("PEGA_AQUI", "CAMBIAR_", "REEMPLAZAR")):
            raise ValueError("INFLUX_TOKEN no está configurado. Revisa infra/.env.")
        if not self.influx_org.strip() or not self.influx_bucket.strip():
            raise ValueError("INFLUX_ORG e INFLUX_BUCKET son obligatorios.")
        if not self.mqtt_host.strip() or not self.mqtt_topic.strip():
            raise ValueError("MQTT_HOST y MQTT_TOPIC son obligatorios.")
        if not self.mqtt_client_id.strip():
            raise ValueError("MQTT_CLIENT_ID no puede estar vacío.")
        if not 1 <= self.mqtt_port <= 65535:
            raise ValueError("MQTT_PORT debe estar entre 1 y 65535.")
        if not math.isfinite(self.reconnect_delay_seconds) or self.reconnect_delay_seconds <= 0:
            raise ValueError("MQTT_RECONNECT_DELAY_SECONDS debe ser mayor que cero.")
        if not math.isfinite(self.anomaly_z_threshold) or self.anomaly_z_threshold <= 0:
            raise ValueError("ANOMALY_Z_THRESHOLD debe ser mayor que cero.")
