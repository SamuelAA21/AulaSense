"""Domain models for AulaSense telemetry."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping

VARIABLES = ("temperature_c", "humidity_pct", "illuminance_lx")


def _valid_number(value: Any) -> bool:
    """Return True for finite numeric values, excluding booleans."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


@dataclass(frozen=True, slots=True)
class TelemetryReading:
    device_id: str
    room_id: str
    timestamp: datetime
    values: dict[str, float]
    simulated_lux: bool = False

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any]) -> "TelemetryReading":
        if not isinstance(payload, Mapping):
            raise ValueError("El mensaje MQTT debe ser un objeto JSON.")

        values = {
            variable: float(payload[variable])
            for variable in VARIABLES
            if _valid_number(payload.get(variable))
        }
        if not values:
            raise ValueError("El mensaje no contiene campos ambientales numéricos válidos.")

        timestamp = datetime.now(timezone.utc)
        raw_timestamp = payload.get("ts_ms")
        if _valid_number(raw_timestamp) and raw_timestamp > 0:
            try:
                timestamp = datetime.fromtimestamp(float(raw_timestamp) / 1000.0, tz=timezone.utc)
            except (OverflowError, OSError, ValueError):
                # Keep server UTC time when the supplied epoch is outside supported bounds.
                pass

        return cls(
            device_id=str(payload.get("device_id") or "unknown"),
            room_id=str(payload.get("room_id") or "room1"),
            timestamp=timestamp,
            values=values,
            simulated_lux=payload.get("sim_lux") is True,
        )


@dataclass(frozen=True, slots=True)
class AnomalyEvent:
    variable: str
    device_id: str
    room_id: str
    timestamp: datetime
    value: float
    robust_z: float
    threshold: float
