# Modelo de datos AulaSense

## Buckets

El proyecto puede escribir en dos destinos independientes:

- **Local:** bucket `aulasense` en el contenedor InfluxDB local.
- **Cloud:** bucket `aulasense` en la organización configurada mediante `CLOUD_INFLUX_ORG`.

No mezclar ni reutilizar el bucket de la práctica académica anterior.

## Medición `environmental`

- Tags: `device_id`, `room_id`; `lux_source=simulated` cuando la lectura de luz proviene del LDR de Wokwi.
- Fields: `temperature_c`, `humidity_pct`, `illuminance_lx` (se escriben solo campos numéricos válidos presentes en el mensaje).
- Timestamp: `ts_ms` del ESP32 si es válido; en su ausencia se usa la hora UTC del backend.

## Medición `anomaly`

- Tags: `variable`, `device_id`, `room_id`.
- Fields: `value`, `robust_z`, `threshold`.
- Timestamp: la misma marca temporal de la lectura que generó el evento.

## Contrato MQTT

- Topic: `aulasense/room1/telemetry`.
- Campos esperados: `device_id`, `room_id`, `ts_ms`, `temperature_c`, `humidity_pct`, `illuminance_lx`.
- `sim_lux=true` identifica la iluminancia orientativa producida por el LDR de la simulación Wokwi; no representa una medición calibrada del BH1750.

El historial del detector se mantiene por combinación de dispositivo, espacio y variable; no se mezclan referencias de distintos nodos.
