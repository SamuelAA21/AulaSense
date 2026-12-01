"""Robust Z-score detector with independent history per device, room and variable."""

from __future__ import annotations

import math
import statistics
from collections import defaultdict, deque
from typing import Mapping

from .models import AnomalyEvent, TelemetryReading


class RobustAnomalyDetector:
    def __init__(
        self,
        *,
        window_size: int,
        min_valid: int,
        threshold: float,
        mad_floors: Mapping[str, float],
    ) -> None:
        if window_size < 1:
            raise ValueError("ANOMALY_WINDOW debe ser mayor que cero.")
        if min_valid < 1 or min_valid > window_size:
            raise ValueError("ANOMALY_MIN_VALID debe estar entre 1 y ANOMALY_WINDOW.")
        if not math.isfinite(threshold) or threshold <= 0:
            raise ValueError("ANOMALY_Z_THRESHOLD debe ser mayor que cero.")
        if any(not math.isfinite(floor) or floor <= 0 for floor in mad_floors.values()):
            raise ValueError("Todos los pisos MAD deben ser mayores que cero.")

        self._window_size = window_size
        self._min_valid = min_valid
        self._threshold = threshold
        self._mad_floors = dict(mad_floors)
        self._history: dict[tuple[str, str, str], deque[float]] = defaultdict(
            lambda: deque(maxlen=self._window_size)
        )

    def evaluate(self, reading: TelemetryReading) -> list[AnomalyEvent]:
        """Evaluate current values against prior samples, then append each sample."""
        events: list[AnomalyEvent] = []
        for variable, value in reading.values.items():
            history_key = (reading.device_id, reading.room_id, variable)
            previous = self._history[history_key]

            if len(previous) >= self._min_valid:
                median = statistics.median(previous)
                mad = statistics.median(abs(sample - median) for sample in previous)
                scale = max(mad, self._mad_floors.get(variable, 1e-9))
                score = 0.6745 * (value - median) / scale
                if abs(score) > self._threshold:
                    events.append(
                        AnomalyEvent(
                            variable=variable,
                            device_id=reading.device_id,
                            room_id=reading.room_id,
                            timestamp=reading.timestamp,
                            value=value,
                            robust_z=score,
                            threshold=self._threshold,
                        )
                    )

            previous.append(value)

        return events
