import unittest
from datetime import datetime, timezone

from aulasense.domain.anomaly_detector import RobustAnomalyDetector
from aulasense.domain.models import TelemetryReading


FLOORS = {"temperature_c": 0.2, "humidity_pct": 1.0, "illuminance_lx": 5.0}


def reading(device: str, value: float, *, room: str = "room1") -> TelemetryReading:
    return TelemetryReading(
        device_id=device,
        room_id=room,
        timestamp=datetime.now(timezone.utc),
        values={"temperature_c": value},
    )


class TelemetryReadingTests(unittest.TestCase):
    def test_parses_firmware_payload_and_timestamp(self):
        item = TelemetryReading.from_payload(
            {
                "device_id": "esp-01",
                "room_id": "room1",
                "ts_ms": 1_700_000_000_000,
                "temperature_c": 24.5,
                "humidity_pct": 61,
                "illuminance_lx": 320,
                "sim_lux": True,
            }
        )
        self.assertEqual(item.device_id, "esp-01")
        self.assertEqual(item.values["temperature_c"], 24.5)
        self.assertTrue(item.simulated_lux)
        self.assertIsNotNone(item.timestamp.tzinfo)

    def test_rejects_payload_without_valid_sensor_values(self):
        with self.assertRaises(ValueError):
            TelemetryReading.from_payload({"temperature_c": float("nan"), "humidity_pct": True})


class RobustAnomalyDetectorTests(unittest.TestCase):
    def make_detector(self):
        return RobustAnomalyDetector(
            window_size=4,
            min_valid=3,
            threshold=3.0,
            mad_floors=FLOORS,
        )

    def test_detects_outlier_after_warmup(self):
        detector = self.make_detector()
        for value in (20.0, 20.0, 20.0):
            self.assertEqual(detector.evaluate(reading("esp-01", value)), [])
        events = detector.evaluate(reading("esp-01", 30.0))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].variable, "temperature_c")
        self.assertGreater(abs(events[0].robust_z), 3.0)

    def test_keeps_history_separate_by_device_and_room(self):
        detector = self.make_detector()
        for value in (20.0, 20.0, 20.0):
            detector.evaluate(reading("esp-01", value, room="room1"))
        # A different device starts with a cold history and must not be flagged.
        self.assertEqual(detector.evaluate(reading("esp-02", 80.0, room="room1")), [])
        # The original device is still evaluated against its own baseline.
        events = detector.evaluate(reading("esp-01", 30.0, room="room1"))
        self.assertEqual(len(events), 1)
        # The same device in another room also starts with a separate baseline.
        self.assertEqual(detector.evaluate(reading("esp-01", 80.0, room="room2")), [])

    def test_validates_window_configuration(self):
        with self.assertRaises(ValueError):
            RobustAnomalyDetector(
                window_size=3,
                min_valid=4,
                threshold=3,
                mad_floors=FLOORS,
            )


if __name__ == "__main__":
    unittest.main()
