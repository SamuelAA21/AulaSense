# Wokwi – Simulación AulaSense IoT (v4 - Montaje Realista en Protoboard)

## Propósito

Este directorio contiene el diseño del circuito del ESP32 para su simulación en [Wokwi](https://wokwi.com). Representa un montaje realista sobre protoboard donde los componentes y las resistencias aprovechan los contactos internos y rieles de alimentación, en lugar de utilizar cables flotantes directos.

Permite desarrollar y depurar el firmware sin hardware físico, utilizando el LDR como alternativa simulada al sensor BH1750, a la vez que reserva e identifica claramente el conector físico para el BH1750 real.

> **Importante:** La simulación no certifica el funcionamiento del hardware físico. Las lecturas del LDR son orientativas y no equivalen a lux calibrados del BH1750.

---

## Componentes del circuito

| ID           | Tipo Wokwi                    | Función                                              | Modo        |
|--------------|-------------------------------|------------------------------------------------------|-------------|
| `esp`        | `wokwi-esp32-devkit-v1`       | Microcontrolador principal (a la derecha)            | Ambos       |
| `bb`         | `wokwi-breadboard`            | Protoboard (medio tamaño) como base del montaje     | Ambos       |
| `dht1`       | `wokwi-dht22`                 | Temperatura y humedad relativa (superior izquierda)  | Ambos       |
| `r_dht`      | `wokwi-resistor` (4.7 kΩ)    | Pull-up DATA entre 3.3V (Col 2) y DATA (Col 3)       | Ambos       |
| `ldr1`       | `wokwi-photoresistor-sensor`  | Sensor analógico de luz (superior centro-derecha)    | Solo Wokwi  |
| `rgb1`       | `wokwi-rgb-led`               | LED de estado cátodo común (inferior, Col 16-19)     | Ambos       |
| `r_red`      | `wokwi-resistor` (330 Ω)      | Resistencia canal Rojo (puente Col 16t -> 16b)       | Ambos       |
| `r_green`    | `wokwi-resistor` (330 Ω)      | Resistencia canal Verde (puente Col 18t -> 18b)      | Ambos       |
| `r_blue`     | `wokwi-resistor` (330 Ω)      | Resistencia canal Azul (puente Col 19t -> 19b)       | Ambos       |
| `lbl_bh1750` | `wokwi-text`                  | Identificación del conector físico BH1750 (Col 24-27)| Físico      |
| `lbl_title`  | `wokwi-text`                  | Encabezado identificativo del prototipo              | Documental  |

---

## Distribución física sobre la protoboard

El circuito implementa conexiones mediante los terminales internos de la protoboard (tiras metálicas de 5 contactos por columna) y los rieles superior/inferior:

### 1. Rieles de alimentación
* **3.3V**: Alimentado desde `esp:3V3` a `bb:tp.1`. Puenteado al riel inferior (`bb:tp.3` a `bb:bp.3`).
* **GND**: Alimentado desde `esp:GND.1` a `bb:tn.1`. Puenteado al riel inferior (`bb:tn.2` a `bb:bn.2`).

### 2. DHT22 y resistencia pull-up (Columnas 2, 3, 5 - Superior)
* **Columna 2t**: VCC (3.3V desde `bb:tp.2`) + `dht1:VCC` + `r_dht:1` (Pin 1 pull-up).
* **Columna 3t**: DATA + `dht1:SDA` + `r_dht:2` (Pin 2 pull-up) + Cable verde a `esp:D4` (GPIO 4).
* **Columna 5t**: GND (desde `bb:tn.5`) + `dht1:GND`.

### 3. LDR - Sensor analógico de simulación (Columnas 11, 12, 13 - Superior)
* **Columna 11t**: VCC (3.3V desde `bb:tp.11`) + `ldr1:VCC`.
* **Columna 12t**: GND (desde `bb:tn.12`) + `ldr1:GND`.
* **Columna 13t**: AO (Señal analógica) + `ldr1:AO` + Cable azul a `esp:D34` (GPIO 34).

### 4. LED RGB y resistencias 330 Ω (Columnas 16, 17, 18, 19 - Inferior)
* **Columna 16**: Control Rojo (`esp:D25` a `16t.a`) -> Resistencia `r_red` (330 Ω) puenteando a `16b.f` -> Ánodo Rojo `rgb1:R` en `16b.j`.
* **Columna 17b**: Cátodo común `rgb1:COM` en `17b.j` -> Jumper negro a riel GND inferior `bb:bn.17`.
* **Columna 18**: Control Verde (`esp:D26` a `18t.a`) -> Resistencia `r_green` (330 Ω) puenteando a `18b.f` -> Ánodo Verde `rgb1:G` en `18b.j`.
* **Columna 19**: Control Azul (`esp:D27` a `19t.a`) -> Resistencia `r_blue` (330 Ω) puenteando a `19b.f` -> Ánodo Azul `rgb1:B` en `19b.j`.

### 5. Conector de cabecera BH1750 físico (Columnas 24, 25, 26, 27 - Superior)
Representa el conector de 4 pines donde se enchufa físicamente el módulo BH1750 (GY-302) en el hardware real:
* **Pin 1 (Col 24t)**: VCC conectado al riel 3.3V (`bb:tp.24`).
* **Pin 2 (Col 25t)**: GND conectado al riel GND (`bb:tn.25`).
* **Pin 3 (Col 26t)**: SDA conectado mediante cable amarillo a `esp:D21` (GPIO 21, bus I²C).
* **Pin 4 (Col 27t)**: SCL conectado mediante cable amarillo a `esp:D22` (GPIO 22, bus I²C).

---

## Código de colores de cables

| Color       | Significado                                                  |
|-------------|--------------------------------------------------------------|
| 🔴 **Rojo**    | Alimentación positiva (+3.3V)                                |
| ⚫ **Negro**   | Tierra (GND)                                                 |
| 🟢 **Verde**   | Señal digital (DHT22 DATA / LED Verde)                       |
| 🔵 **Azul**    | Señal analógica (LDR AO) / Control LED Azul                  |
| 🟡 **Amarillo**| Bus I²C (SDA GPIO 21, SCL GPIO 22 para conector BH1750)     |
| 🟠 **Naranja** | Derivación pull-up DHT22                                     |

---

## Estados del LED RGB

| Color   | Estado del sistema                                     |
|---------|--------------------------------------------------------|
| 🔵 Azul  | Conectando a Wi-Fi o MQTT / reconexión en curso        |
| 🟢 Verde | Sistema operativo y telemetría publicada correctamente |
| 🔴 Rojo  | Error de sensor, inicialización o falla de broker      |
| ⚫ Apagado| Sistema en reposo o deshabilitado                     |

---

## Modos de compilación

```bash
# Simulación Wokwi (DHT22 + LDR + LED RGB)
cd firmware && pio run -e wokwi

# Hardware físico (DHT22 + BH1750 + LED RGB)
cd firmware && pio run -e hardware
```

---

## Cómo abrir y ejecutar la simulación

### En VS Code con extensión Wokwi
1. Compilar firmware: `cd firmware && pio run -e wokwi`.
2. Abrir `wokwi/diagram.json`.
3. Presionar `F1` y seleccionar **Wokwi: Start Simulator**.

### En Wokwi Web
1. Abrir [https://wokwi.com/projects/new/esp32](https://wokwi.com/projects/new/esp32).
2. Pegar el contenido de `diagram.json` en la pestaña Diagram.
3. Copiar los archivos de `firmware/` y presionar **Play**.
