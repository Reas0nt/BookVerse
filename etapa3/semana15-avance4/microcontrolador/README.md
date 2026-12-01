# Microcontrolador - Registro Histórico de Condiciones Ambientales

Nodo sensor basado en ESP32 que mide temperatura, humedad y conteo de personas,
y las envía a la API del MVP (`POST /api/lecturas`). Incluye un simulador en
Python para la demo sin hardware.

## Conexiones

| Componente            | Pin del componente | Pin del ESP32 |
|-----------------------|--------------------|---------------|
| DHT22                 | VCC (+)            | 3V3           |
| DHT22                 | DATA               | GPIO 4        |
| DHT22                 | GND                | GND           |
| Sensor de presencia   | VCC               | 3V3           |
| Sensor de presencia   | OUT (señal)        | GPIO 5        |
| Sensor de presencia   | GND                | GND           |

Notas:
- El DHT22 necesita una resistencia pull-up de 4,7 kΩ–10 kΩ entre DATA y 3V3
  (muchos módulos ya la incluyen).
- El pin de presencia se configura con `INPUT_PULLUP`. Si el módulo entrega un
  pulso al revés, cambie `PRESENCE_EDGE` a `RISING` en el sketch.

## Librerías

Instalar desde el Gestor de Librerías del Arduino IDE:

- **DHT sensor library** (Adafruit), que pide además **Adafruit Unified Sensor**.
- Placa: **esp32** (Espressif). Incluye `WiFi`, `HTTPClient` y `time`.

## Configuración y carga

1. Abrir `bookverse_esp32/bookverse_esp32.ino` en el Arduino IDE.
2. Reemplazar las constantes del inicio del archivo:
   - `WIFI_SSID` y `WIFI_PASSWORD`
   - `SERVER_URL` (por ejemplo `http://192.168.1.100:5000`, sin barra final)
   - `SENSOR_ID_*`, que deben coincidir con los sensores registrados en la base de datos
3. Seleccionar la placa **ESP32 Dev Module** y el puerto COM correspondiente.
4. Cargar el sketch (**Upload**) y abrir el Monitor Serie a 115200 baudios.

Cada 60 segundos el nodo envía tres lecturas. Un código 201 indica que el
servidor la guardó; 409 significa duplicado (no se reintenta); 400 significa
datos rechazados; los errores de red se reintentan hasta 3 veces con espera
creciente.

## Simulador (sin hardware)

Requiere solo Python 3 (biblioteca estándar). Con el servidor del MVP en
ejecución:

```bash
python simulador.py --url http://127.0.0.1:5000 --ciclos 24
```

Opciones principales:

| Opción        | Por defecto             | Descripción                                              |
|---------------|-------------------------|----------------------------------------------------------|
| `--url`       | `http://127.0.0.1:5000` | URL base del servidor                                    |
| `--ciclos`    | `24`                    | Número de ciclos (un ciclo = una lectura por sensor)     |
| `--intervalo` | `0`                     | Segundos entre ciclos                                    |
| `--inicio`    | hace `ciclos` horas     | Primera fecha/hora, formato `YYYY-MM-DDTHH:MM:SS`        |
| `--anomalias` | `0.1`                   | Probabilidad de un valor fuera de rango                  |
| `--seed`      | aleatoria               | Semilla para repetir la misma secuencia de valores       |

Al terminar muestra un resumen con las lecturas creadas, duplicadas, rechazadas
y los errores de red. Ver todas las opciones con `python simulador.py --help`.

## Tests

Desde la raíz del repositorio:

```bash
venv/Scripts/python.exe -m pytest etapa3/semana15-avance4/microcontrolador -q
```

Los tests cubren las funciones puras del simulador (rangos, formato de payload,
secuencia horaria, determinismo con semilla) y el bucle principal contra un
servidor HTTP falso que implementa `/api/sensores` y `/api/lecturas`.
