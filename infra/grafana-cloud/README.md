# Grafana Cloud — AulaSense

El backend Cloud escribe en InfluxDB Cloud; Grafana Cloud consulta ese bucket mediante un datasource InfluxDB con Flux.

## Datasource

Usar el datasource de AulaSense que ya existe, si su prueba de conexión fue exitosa. Si debe crearse de nuevo:

- Product: InfluxDB.
- Query language: Flux.
- URL: valor de `CLOUD_INFLUX_URL`.
- Organization: valor exacto de `CLOUD_INFLUX_ORG` (en la captura proporcionada: `IOT`).
- Default bucket: valor de `CLOUD_INFLUX_BUCKET` (en la captura: `aulasense`).
- Token: `CLOUD_INFLUX_GRAFANA_READ_TOKEN`, con permiso de lectura del bucket.

No uses el token de escritura del procesador para Grafana si puedes crear uno de solo lectura.

## Importar dashboard

1. Abre **Dashboards → New → Import** en Grafana Cloud.
2. Selecciona `aulasense-dashboard.json`.
3. En el selector de datasource, elige el datasource Cloud de AulaSense que ya configuraste.
4. Guarda el dashboard dentro de la carpeta `AulaSense`.

El dashboard usa bucket `aulasense`, mediciones `environmental` y `anomaly`, y los campos descritos en `../../docs/modelo_datos.md`.

Los paneles aparecerán vacíos hasta que `processor-cloud` esté activo y reciba telemetría MQTT.
