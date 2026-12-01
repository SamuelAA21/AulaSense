# Changelog

## v1.0.0 — 2026-12-01

- Se integra una interfaz local minimalista con recomendaciones de ventilación e iluminación.
- Se añade un temporizador de enfoque y descanso con recordatorio MQTT sobre el LED RGB.
- El firmware se suscribe al tópico de control y muestra el aviso en amarillo.
- Se incorpora una página pública responsive para GitHub Pages.
- La página queda preparada para telemetría casi en tiempo real mediante una API protegida.
- Se añade un Cloudflare Worker que consulta la última lectura de InfluxDB Cloud sin exponer el token.
- Se actualizan arquitectura, instrucciones, seguridad y pruebas del proyecto.

## 2026-11-30 — Integración local + Cloud y limpieza de la base revisada

- Se conserva el firmware modular más reciente: selección `wokwi`/`hardware`, DHT22, LDR/BH1750 y LED RGB.
- Se reorganiza el backend por capas: `domain`, `application` e `infrastructure`.
- Se mantiene el historial de anomalías separado por dispositivo, espacio y variable.
- Se agrega `processor-cloud` bajo el perfil Compose `cloud`; el procesador local permanece independiente.
- Se asignan `MQTT_CLIENT_ID` distintos para impedir que los dos consumidores se desconecten entre sí.
- Se separan endpoint, organización, bucket y tokens local/Cloud mediante variables de entorno.
- Se añade configuración de aprovisionamiento de datasource y dashboard para Grafana local.
- Se añade copia del dashboard para importarlo en Grafana Cloud y guía de configuración.
- Se agregan scripts PowerShell y Bash para crear el archivo de contraseñas MQTT.
- Se agregan pruebas unitarias del modelo de telemetría y detector robusto.
- Se eliminan copias de respaldo `.bak*` y ZIP anidado que duplicaban los archivos activos.
- No se incluyen credenciales reales. `infra/.env` contiene exclusivamente marcadores para completar.

## Pendientes de validación en el entorno del usuario

- Ejecutar Docker Compose local y local + Cloud.
- Verificar escritura real en ambos buckets.
- Compilar PlatformIO para `wokwi` y `hardware`.
- Probar publicación del ESP32 y mediciones físicas.
