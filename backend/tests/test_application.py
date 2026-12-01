import unittest
from datetime import datetime, timezone

from aulasense.application.telemetry_processor import TelemetryProcessor
from aulasense.domain.anomaly_detector import RobustAnomalyDetector
from aulasense.domain.models import TelemetryReading


class FakeWriter:
    def __init__(self):
        self.environmental = []
        self.anomalies = []

    def write_environmental(self, reading):
        self.environmental.append(reading)

    def write_anomaly(self, event):
        self.anomalies.append(event)


class TelemetryProcessorTests(unittest.TestCase):
    def test_writes_environmental_and_detected_anomaly(self):
        writer = FakeWriter()
        detector = RobustAnomalyDetector(
            window_size=3,
            min_valid=2,
            threshold=3.0,
            mad_floors={"temperature_c": 0.2},
        )
        processor = TelemetryProcessor(writer, detector)
        timestamp = datetime.now(timezone.utc)

        for value in (20.0, 20.0, 30.0):
            processor.process(
                TelemetryReading(
                    device_id="esp-01",
                    room_id="room1",
                    timestamp=timestamp,
                    values={"temperature_c": value},
                )
            )

        self.assertEqual(len(writer.environmental), 3)
        self.assertEqual(len(writer.anomalies), 1)
        self.assertEqual(writer.anomalies[0].value, 30.0)


if __name__ == "__main__":
    unittest.main()
