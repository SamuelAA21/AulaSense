"""Application use case for processing a telemetry message."""

from __future__ import annotations

import logging
from typing import Protocol

from aulasense.domain.anomaly_detector import RobustAnomalyDetector
from aulasense.domain.models import AnomalyEvent, TelemetryReading


class TelemetryWriter(Protocol):
    """Output port implemented by the InfluxDB adapter."""

    def write_environmental(self, reading: TelemetryReading) -> None: ...

    def write_anomaly(self, event: AnomalyEvent) -> None: ...


class TelemetryProcessor:
    def __init__(self, writer: TelemetryWriter, detector: RobustAnomalyDetector) -> None:
        self._writer = writer
        self._detector = detector
        self._logger = logging.getLogger(self.__class__.__name__)

    def process(self, reading: TelemetryReading) -> list[AnomalyEvent]:
        self._writer.write_environmental(reading)
        anomalies = self._detector.evaluate(reading)
        for event in anomalies:
            self._writer.write_anomaly(event)
            self._logger.warning(
                "ANOMALÍA device=%s room=%s variable=%s value=%.3f robust_z=%.2f threshold=%.2f",
                event.device_id,
                event.room_id,
                event.variable,
                event.value,
                event.robust_z,
                event.threshold,
            )
        return anomalies
