#!/usr/bin/env bash
set -euo pipefail
CONFIG_PATH="$(cd "$(dirname "$0")/../mosquitto" && pwd)"

echo "Define una contraseña para aula_device (ESP32)."
docker run --rm -it -v "${CONFIG_PATH}:/mosquitto/config" eclipse-mosquitto:2 mosquitto_passwd -c /mosquitto/config/passwordfile aula_device

echo "Define una contraseña para backend (procesadores local y cloud)."
docker run --rm -it -v "${CONFIG_PATH}:/mosquitto/config" eclipse-mosquitto:2 mosquitto_passwd /mosquitto/config/passwordfile backend

echo "passwordfile creado. Actualiza infra/.env y firmware/include/secrets.h con las mismas contraseñas."
