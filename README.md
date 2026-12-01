# AulaSense IoT

[![GitHub Pages](https://github.com/SamuelAA21/AulaSense/actions/workflows/pages.yml/badge.svg)](https://github.com/SamuelAA21/AulaSense/actions/workflows/pages.yml)
[![Release](https://img.shields.io/github/v/release/SamuelAA21/AulaSense)](https://github.com/SamuelAA21/AulaSense/releases)
[![PlatformIO](https://img.shields.io/badge/firmware-PlatformIO-f5822a)](firmware/)

AulaSense convierte un espacio de estudio en un entorno medible y comprensible. Un ESP32 recoge temperatura, humedad e iluminación; el sistema procesa las lecturas, conserva el historial local y en la nube, detecta anomalías y presenta recomendaciones como **“conviene ventilar”** o **“hace falta más luz”**.

**[Abrir la página pública](https://samuelaa21.github.io/AulaSense/)**

La página admite dos estados: muestra telemetría real cada 10 segundos cuando está configurada la API protegida, y usa una demostración interactiva claramente identificada cuando la API no está disponible. Ningún token se entrega al navegador.

## Qué incluye

- ESP32 con DHT22, LDR analógico y LED RGB.
- Telemetría MQTT autenticada cada 10 segundos.
- Procesamiento Python y detección robusta de anomalías después de 50 lecturas.
- Escritura simultánea en InfluxDB local e InfluxDB Cloud.
- Grafana local y Grafana Cloud para análisis técnico.
- Interfaz local con recomendaciones y temporizador de estudio.
- Recordatorio físico: el LED RGB parpadea en amarillo al terminar una sesión.
- Página pública en GitHub Pages preparada para consultar datos reales sin exponer secretos.

## Arquitectura

```mermaid
flowchart LR
    ESP[ESP32<br/>DHT22 + LDR + LED RGB] -->|telemetría| MQTT[Mosquitto]
    MQTT --> LOCAL[Procesador local]
    MQTT --> CLOUD[Procesador cloud]
    MQTT --> UI[Interfaz local]
    UI -->|recordatorio| MQTT
    MQTT -->|control| ESP
    LOCAL --> IL[InfluxDB local]
    CLOUD --> IC[InfluxDB Cloud]
    IL --> GL[Grafana local]
    IC --> GC[Grafana Cloud]
    IC --> API[API protegida<br/>Cloudflare Worker]
    API --> PAGE[GitHub Pages]
```

GitHub Pages sirve únicamente los archivos estáticos. El Worker consulta InfluxDB Cloud por HTTPS, guarda el token como secreto y devuelve solo la última lectura. Así se obtiene una vista pública casi en tiempo real sin publicar credenciales ni abrir el broker MQTT a Internet.

## Hardware y conexiones

| Componente | ESP32 | Nota |
|---|---:|---|
| DHT22 DATA | GPIO 4 | Alimentación a 3,3 V y GND |
| Punto medio LDR + resistencia 10 kΩ | GPIO 34 | Entrada analógica; nunca superar 3,3 V |
| LED RGB rojo | GPIO 25 | Resistencia de 220–330 Ω |
| LED RGB verde | GPIO 26 | Resistencia de 220–330 Ω |
| LED RGB azul | GPIO 27 | Resistencia de 220–330 Ω |
| Cátodo común del LED | GND | El firmware está configurado para cátodo común |

## Inicio rápido

### 1. Configurar archivos privados

```powershell
Copy-Item infra/.env.example infra/.env
Copy-Item firmware/include/secrets.example.h firmware/include/secrets.h
```

En `secrets.h`, configura el Wi-Fi, la contraseña MQTT de `aula_device` y la IPv4 local del computador en `MQTT_HOST`. En `infra/.env`, configura InfluxDB, Grafana, MQTT e InfluxDB Cloud. Estos archivos están excluidos de Git.

### 2. Crear credenciales MQTT

Desde `infra/`:

```powershell
.\scripts\setup-mqtt-passwords.ps1
```

Usa en `secrets.h` la contraseña asignada a `aula_device` y en `.env` la asignada a `backend`.

### 3. Levantar servicios

```powershell
cd infra
docker compose --profile cloud up -d --build
docker compose --profile cloud ps
```

| Servicio | Dirección |
|---|---|
| Interfaz AulaSense | http://localhost:8000 |
| Grafana | http://localhost:3000 |
| InfluxDB | http://localhost:8086 |
| MQTT | Puerto 1883 en la LAN |

Para detener sin borrar datos:

```powershell
docker compose down
```

No uses `docker compose down -v` salvo que quieras eliminar los volúmenes persistentes.

### 4. Compilar y cargar el ESP32

```powershell
cd firmware
pio run -e hardware
pio run -e hardware -t upload
pio device monitor -b 115200
```

Si la placa no entra automáticamente en modo de carga, mantén **BOOT**, pulsa y suelta **EN/RST**, y después suelta **BOOT**.

## Recomendaciones y descanso

- Ventilar si la temperatura es igual o superior a 27 °C o la humedad es igual o superior a 70 %.
- Aumentar la luz si la lectura es inferior a 300 lx.
- Mostrar un estado equilibrado cuando no se supera ningún umbral.
- Considerar el dispositivo desconectado si no llega una lectura reciente.

El temporizador usa sesiones de 25 minutos y descansos de 5 minutos. Al terminar publica en `aulasense/room1/control`; el ESP32 parpadea en amarillo durante 45 segundos.

## Contrato MQTT

Telemetría: `aulasense/room1/telemetry`

```json
{
  "device_id": "aulasense-esp32-01",
  "room_id": "room1",
  "ts_ms": 1790000000000,
  "temperature_c": 24.8,
  "humidity_pct": 61.0,
  "illuminance_lx": 320.0
}
```

Control: `aulasense/room1/control`

```json
{"command": "break_reminder", "duration_seconds": 45}
```

## Página pública con datos reales

El código de la API está en `cloud/live-api/`. Para desplegarlo se requiere una cuenta gratuita de Cloudflare:

```powershell
cd cloud/live-api
npm install
npx wrangler login
npx wrangler secret put INFLUX_TOKEN
npx wrangler deploy
```

Antes del despliegue, copia `wrangler.jsonc.example` como `wrangler.jsonc` y completa `INFLUX_URL`, `INFLUX_ORG`, `INFLUX_BUCKET` y `ALLOWED_ORIGIN`. Después escribe la URL devuelta por Wrangler en `docs/assets/config.js`. El navegador consulta `/api/status` cada 10 segundos.

## Detección de anomalías

El backend conserva historiales independientes por dispositivo, aula y variable. Después de 50 observaciones previas calcula una puntuación Z robusta sobre una ventana de 60 muestras. Con el intervalo de 10 segundos, el calentamiento inicial tarda aproximadamente 8 minutos y 30 segundos.

## Pruebas

```powershell
$env:PYTHONPATH = "backend"
python -m unittest discover -s backend/tests -v
pio run -d firmware -e hardware
docker compose -f infra/docker-compose.yml --profile cloud config --quiet
```

## Estructura

```text
AulaSense/
├── backend/       Procesamiento, dominio, MQTT e InfluxDB
├── cloud/         API protegida para la página pública
├── dashboard/     Interfaz local conectada al MQTT real
├── docs/          Sitio estático para GitHub Pages
├── firmware/      Código PlatformIO del ESP32
├── infra/         Docker Compose, Mosquitto, InfluxDB y Grafana
└── wokwi/         Simulación y documentación de montaje
```

## Seguridad

- No publiques `infra/.env`, `firmware/include/secrets.h`, `infra/mosquitto/passwordfile`, `.dev.vars` ni `wrangler.jsonc`.
- No redirijas el puerto 1883 desde el router.
- No incluyas un token de InfluxDB en `docs/`; debe existir únicamente como secreto del Worker.
- GitHub Pages no recibe contraseñas: solo consume la respuesta pública y limitada de la API.

Proyecto académico de IoT. Consulta [CHANGELOG.md](CHANGELOG.md) para el historial de versiones.
