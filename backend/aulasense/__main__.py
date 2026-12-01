"""Application composition root."""

from __future__ import annotations

import logging

from aulasense.application.telemetry_processor import TelemetryProcessor
from aulasense.domain.anomaly_detector import RobustAnomalyDetector
from aulasense.infrastructure.config import Settings
from aulasense.infrastructure.influx_writer import InfluxDBTelemetryWriter
from aulasense.infrastructure.mqtt_subscriber import MqttSubscriber


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s - %(message)s",
    )
    settings = Settings.from_environment()
    writer = InfluxDBTelemetryWriter(
        url=settings.influx_url,
        token=settings.influx_token,
        org=settings.influx_org,
        bucket=settings.influx_bucket,
    )
    detector = RobustAnomalyDetector(
        window_size=settings.anomaly_window,
        min_valid=settings.anomaly_min_valid,
        threshold=settings.anomaly_z_threshold,
        mad_floors=settings.mad_floors,
    )
    processor = TelemetryProcessor(writer=writer, detector=detector)
    subscriber = MqttSubscriber(settings=settings, process_reading=processor.process)
    try:
        subscriber.run_forever()
    finally:
        writer.close()


if __name__ == "__main__":
    main()
