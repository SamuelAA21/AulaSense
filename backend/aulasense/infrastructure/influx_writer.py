"""InfluxDB adapter for writing AulaSense measurements."""

from __future__ import annotations

from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

from aulasense.domain.models import AnomalyEvent, TelemetryReading


class InfluxDBTelemetryWriter:
    def __init__(self, *, url: str, token: str, org: str, bucket: str) -> None:
        self._org = org
        self._bucket = bucket
        self._client = InfluxDBClient(url=url, token=token, org=org)
        self._write_api = self._client.write_api(write_options=SYNCHRONOUS)

    def write_environmental(self, reading: TelemetryReading) -> None:
        point = Point("environmental").tag("device_id", reading.device_id).tag("room_id", reading.room_id)
        for field, value in reading.values.items():
            point = point.field(field, value)
        if reading.simulated_lux:
            point = point.tag("lux_source", "simulated")
        self._write_api.write(
            bucket=self._bucket,
            org=self._org,
            record=point.time(reading.timestamp, WritePrecision.MS),
        )

    def write_anomaly(self, event: AnomalyEvent) -> None:
        point = (
            Point("anomaly")
            .tag("variable", event.variable)
            .tag("device_id", event.device_id)
            .tag("room_id", event.room_id)
            .field("value", event.value)
            .field("robust_z", event.robust_z)
            .field("threshold", event.threshold)
            .time(event.timestamp, WritePrecision.MS)
        )
        self._write_api.write(bucket=self._bucket, org=self._org, record=point)

    def close(self) -> None:
        self._write_api.close()
        self._client.close()
