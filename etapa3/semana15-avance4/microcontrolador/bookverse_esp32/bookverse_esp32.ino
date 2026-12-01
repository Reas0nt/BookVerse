/*
 * BookVerse - ESP32 environmental sensor node
 *
 * Reads a DHT22 (temperature and humidity) and a presence / IR beam sensor
 * that counts people entering. Every 60 seconds it posts three readings to
 *   POST {SERVER_URL}/api/lecturas
 * as JSON: {"sensor_id": "...", "valor": n, "fecha_hora": "YYYY-MM-DDTHH:MM:SS"}
 *
 * Libraries (Arduino Library Manager):
 *   - "DHT sensor library" by Adafruit (requires "Adafruit Unified Sensor")
 *   - WiFi, HTTPClient and time are part of the ESP32 Arduino core.
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <DHT.h>
#include <time.h>

// ---------------------------------------------------------------------------
// Configuration (replace the placeholders before flashing)
// ---------------------------------------------------------------------------
const char* WIFI_SSID     = "TU_SSID";
const char* WIFI_PASSWORD = "TU_PASSWORD";
const char* SERVER_URL    = "http://192.168.1.100:5000";  // no trailing slash

// Sensor IDs must match the "sensor" rows registered in the database.
const char* SENSOR_ID_TEMPERATURA = "T-CEN-01";
const char* SENSOR_ID_HUMEDAD     = "H-CEN-01";
const char* SENSOR_ID_PERSONAS    = "P-CEN-01";

// Pins
const uint8_t PIN_DHT      = 4;   // DHT22 data line
const uint8_t PIN_PRESENCE = 5;   // presence / IR beam sensor
const int     DHT_TYPE     = DHT22;

// Presence counter
const uint32_t DEBOUNCE_MS = 300;             // ignore edges closer than this
const int      PRESENCE_EDGE = FALLING;       // beam broken -> LOW; use RISING if your module is inverted

// Time: Chile (Santiago) with DST rules, POSIX TZ format
const char* TZ_CHILE   = "<-04>4<-03>,M9.1.6/24,M4.1.6/24";
const char* NTP_SERVER = "pool.ntp.org";

// Scheduling and retries
const uint32_t SEND_INTERVAL_MS = 60000;      // post every 60 s
const uint8_t  MAX_RETRIES      = 3;          // network failures only
const uint32_t RETRY_BASE_MS    = 1000;       // backoff: 1 s, 2 s, 4 s
const uint32_t WIFI_TIMEOUT_MS  = 20000;
const uint32_t NTP_TIMEOUT_MS   = 15000;

// ---------------------------------------------------------------------------
// State
// ---------------------------------------------------------------------------
DHT dht(PIN_DHT, DHT_TYPE);

// Shared with the interrupt handler: volatile + critical section for reads.
volatile uint32_t personCount = 0;
volatile uint32_t lastEdgeMs  = 0;
portMUX_TYPE countMux = portMUX_INITIALIZER_UNLOCKED;

uint32_t lastSendMs = 0;

// ---------------------------------------------------------------------------
// Interrupt handler: count one person per debounced edge
// ---------------------------------------------------------------------------
void IRAM_ATTR onPresenceEdge() {
  uint32_t now = millis();
  if (now - lastEdgeMs < DEBOUNCE_MS) {
    return;  // bounce or the same passage, ignore
  }
  lastEdgeMs = now;
  portENTER_CRITICAL_ISR(&countMux);
  personCount++;
  portEXIT_CRITICAL_ISR(&countMux);
}

// Returns the current count without clearing it.
uint32_t readPersonCount() {
  portENTER_CRITICAL(&countMux);
  uint32_t value = personCount;
  portEXIT_CRITICAL(&countMux);
  return value;
}

// Subtracts the amount that was successfully reported, so people counted
// while the HTTP request was in flight are not lost.
void consumePersonCount(uint32_t reported) {
  portENTER_CRITICAL(&countMux);
  personCount = (personCount > reported) ? personCount - reported : 0;
  portEXIT_CRITICAL(&countMux);
}

// ---------------------------------------------------------------------------
// Connectivity
// ---------------------------------------------------------------------------
bool connectWiFi() {
  Serial.printf("Conectando a WiFi %s", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  uint32_t start = millis();
  while (WiFi.status() != WL_CONNECTED) {
    if (millis() - start > WIFI_TIMEOUT_MS) {
      Serial.println("\nNo se pudo conectar a WiFi");
      return false;
    }
    delay(500);
    Serial.print(".");
  }
  Serial.printf("\nWiFi conectado, IP: %s\n", WiFi.localIP().toString().c_str());
  return true;
}

bool syncTime() {
  configTzTime(TZ_CHILE, NTP_SERVER);
  struct tm timeinfo;
  if (!getLocalTime(&timeinfo, NTP_TIMEOUT_MS)) {
    Serial.println("No se pudo sincronizar la hora con NTP");
    return false;
  }
  Serial.println("Hora sincronizada con NTP");
  return true;
}

// Formats the current local time as YYYY-MM-DDTHH:MM:SS. Returns false if
// the clock has not been synchronised yet.
bool currentTimestamp(char* buffer, size_t size) {
  struct tm timeinfo;
  if (!getLocalTime(&timeinfo, 1000)) {
    return false;
  }
  strftime(buffer, size, "%Y-%m-%dT%H:%M:%S", &timeinfo);
  return true;
}

// ---------------------------------------------------------------------------
// HTTP
// ---------------------------------------------------------------------------
// Posts one reading. Returns the HTTP status code, or a negative value for
// network failures (as returned by HTTPClient::POST).
int postReading(const char* sensorId, const String& value, const char* timestamp) {
  char body[192];
  snprintf(body, sizeof(body),
           "{\"sensor_id\": \"%s\", \"valor\": %s, \"fecha_hora\": \"%s\"}",
           sensorId, value.c_str(), timestamp);

  String url = String(SERVER_URL) + "/api/lecturas";
  HTTPClient http;
  http.begin(url);
  http.addHeader("Content-Type", "application/json");
  int code = http.POST(body);
  http.end();
  return code;
}

// Posts a reading, retrying only on network failures (code < 0).
// Returns true when the server has the reading stored: 201 (created) or
// 409 (already stored, e.g. the response to an earlier POST was lost).
bool sendReading(const char* sensorId, const String& value, const char* timestamp) {
  for (uint8_t attempt = 0; attempt <= MAX_RETRIES; attempt++) {
    int code = postReading(sensorId, value, timestamp);

    if (code == 201) {
      Serial.printf("[%s] %s guardado (201)\n", sensorId, value.c_str());
      return true;
    }
    if (code == 409) {
      Serial.printf("[%s] lectura ya guardada (409), no se reintenta\n", sensorId);
      return true;  // stored already: counts as sent, never retried
    }
    if (code == 400) {
      Serial.printf("[%s] datos rechazados por el servidor (400)\n", sensorId);
      return false;
    }
    if (code < 0) {
      Serial.printf("[%s] error de red (%d), intento %d de %d\n",
                    sensorId, code, attempt + 1, MAX_RETRIES + 1);
      if (attempt < MAX_RETRIES) {
        delay(RETRY_BASE_MS << attempt);  // 1 s, 2 s, 4 s
      }
      continue;
    }
    Serial.printf("[%s] respuesta inesperada (%d), no se reintenta\n", sensorId, code);
    return false;
  }
  Serial.printf("[%s] lectura descartada tras %d reintentos\n", sensorId, MAX_RETRIES);
  return false;
}

// ---------------------------------------------------------------------------
// Measurement cycle
// ---------------------------------------------------------------------------
void runCycle() {
  char timestamp[24];
  if (!currentTimestamp(timestamp, sizeof(timestamp))) {
    Serial.println("Hora no disponible, ciclo omitido");
    return;
  }

  // DHT22: a failed read returns NaN. Skip that reading instead of sending garbage.
  float temperature = dht.readTemperature();
  float humidity    = dht.readHumidity();

  if (isnan(temperature)) {
    Serial.println("Lectura de temperatura invalida (NaN), se omite");
  } else {
    sendReading(SENSOR_ID_TEMPERATURA, String(temperature, 1), timestamp);
  }

  if (isnan(humidity)) {
    Serial.println("Lectura de humedad invalida (NaN), se omite");
  } else {
    sendReading(SENSOR_ID_HUMEDAD, String(humidity, 1), timestamp);
  }

  // People count: reset (consume) only after the server accepted it.
  uint32_t people = readPersonCount();
  if (sendReading(SENSOR_ID_PERSONAS, String(people), timestamp)) {
    consumePersonCount(people);
  }
}

// ---------------------------------------------------------------------------
// Arduino entry points
// ---------------------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\nBookVerse ESP32 - iniciando");

  dht.begin();
  pinMode(PIN_PRESENCE, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PIN_PRESENCE), onPresenceEdge, PRESENCE_EDGE);

  if (connectWiFi()) {
    syncTime();
  }
  lastSendMs = millis() - SEND_INTERVAL_MS;  // first cycle runs right away
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi desconectado, reconectando...");
    if (!connectWiFi()) {
      delay(5000);
      return;
    }
    syncTime();  // the clock was never synced if WiFi was down at boot
  }

  if (millis() - lastSendMs >= SEND_INTERVAL_MS) {
    lastSendMs = millis();
    runCycle();
  }

  delay(100);
}
