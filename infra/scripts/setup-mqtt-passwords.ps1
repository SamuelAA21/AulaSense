$ErrorActionPreference = "Stop"
$configPath = (Resolve-Path (Join-Path $PSScriptRoot "..\mosquitto")).Path

Write-Host "Creando archivo de contraseñas de Mosquitto..." -ForegroundColor Cyan
Write-Host "Define una contraseña para el usuario aula_device (ESP32)."
docker run --rm -it -v "${configPath}:/mosquitto/config" eclipse-mosquitto:2 mosquitto_passwd -c /mosquitto/config/passwordfile aula_device
if ($LASTEXITCODE -ne 0) { throw "No se pudo crear la contraseña de aula_device." }

Write-Host "Define ahora la contraseña para el usuario backend (procesadores local y cloud)."
docker run --rm -it -v "${configPath}:/mosquitto/config" eclipse-mosquitto:2 mosquitto_passwd /mosquitto/config/passwordfile backend
if ($LASTEXITCODE -ne 0) { throw "No se pudo crear la contraseña de backend." }

Write-Host "Archivo passwordfile creado. Copia la contraseña de backend en infra/.env y la de aula_device en firmware/include/secrets.h." -ForegroundColor Green
