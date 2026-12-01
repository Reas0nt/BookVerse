-- RF-11 - Almacenamiento de datos de sensores ambientales (SQLite).
-- Traducción de etapa3/semana13-avance2/schema_rf11.sql (MySQL) para el MVP.
-- Los ENUM se reemplazan por CHECK. fecha_hora se guarda como TEXT ISO
-- "YYYY-MM-DDTHH:MM:SS", que ordena correctamente en comparaciones de texto.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sucursal (
  id     INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
  nombre TEXT    NOT NULL UNIQUE CHECK (length(nombre) BETWEEN 1 AND 80)
);

CREATE TABLE IF NOT EXISTS sensor (
  id          TEXT    NOT NULL PRIMARY KEY,
  sucursal_id INTEGER NOT NULL REFERENCES sucursal (id),
  tipo        TEXT    NOT NULL CHECK (tipo IN ('TEMPERATURA', 'HUMEDAD', 'CONTEO_PERSONAS')),
  ubicacion   TEXT    NOT NULL CHECK (length(ubicacion) BETWEEN 1 AND 80)
);
CREATE INDEX IF NOT EXISTS ix_sensor_sucursal ON sensor (sucursal_id);

CREATE TABLE IF NOT EXISTS umbral (
  id          INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
  sucursal_id INTEGER NOT NULL REFERENCES sucursal (id),
  tipo        TEXT    NOT NULL CHECK (tipo IN ('TEMPERATURA', 'HUMEDAD', 'CONTEO_PERSONAS')),
  minimo      REAL    NOT NULL,
  maximo      REAL    NOT NULL,
  UNIQUE (sucursal_id, tipo),
  CHECK (minimo < maximo)
);

CREATE TABLE IF NOT EXISTS lectura (
  id         INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
  sensor_id  TEXT    NOT NULL REFERENCES sensor (id),
  valor      REAL    NOT NULL,
  fecha_hora TEXT    NOT NULL,
  -- Una lectura por sensor e instante: un reintento no puede duplicarla.
  UNIQUE (sensor_id, fecha_hora)
);

CREATE TABLE IF NOT EXISTS alerta (
  id         INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
  sensor_id  TEXT    NOT NULL REFERENCES sensor (id),
  lectura_id INTEGER NULL REFERENCES lectura (id),
  tipo       TEXT    NOT NULL CHECK (tipo IN ('FUERA_DE_RANGO', 'SENSOR_SIN_DATOS')),
  mensaje    TEXT    NOT NULL,
  fecha_hora TEXT    NOT NULL,
  -- Una alerta FUERA_DE_RANGO debe apuntar a la lectura que la causó.
  CHECK (tipo <> 'FUERA_DE_RANGO' OR lectura_id IS NOT NULL)
);
CREATE INDEX IF NOT EXISTS ix_alerta_sensor_fecha ON alerta (sensor_id, fecha_hora);

-- Registro de inserciones fallidas. Sin FK a propósito: el sensor puede no existir.
CREATE TABLE IF NOT EXISTS error_insercion (
  id                 INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
  sensor_id          TEXT    NOT NULL,
  valor              REAL    NOT NULL,
  fecha_hora_lectura TEXT    NOT NULL,
  mensaje            TEXT    NOT NULL,
  intentos           INTEGER NOT NULL CHECK (intentos >= 1),
  fecha_hora_error   TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_error_sensor ON error_insercion (sensor_id);

-- RF-13 - Evaluación de pruebas de funcionamiento (rf13.py).
-- Idempotente: se ejecuta también sobre bases existentes al iniciar la app.
CREATE TABLE IF NOT EXISTS prueba_funcionamiento (
  id                 INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
  codigo             TEXT    NOT NULL UNIQUE CHECK (length(codigo) BETWEEN 1 AND 20),
  descripcion        TEXT    NOT NULL CHECK (length(descripcion) BETWEEN 1 AND 300),
  resultado_esperado TEXT    NOT NULL CHECK (length(resultado_esperado) BETWEEN 1 AND 300),
  resultado_obtenido TEXT    NULL,
  estado             TEXT    NOT NULL DEFAULT 'PENDIENTE'
                     CHECK (estado IN ('PENDIENTE', 'APROBADA', 'DESVIACION', 'ERROR')),
  observacion        TEXT    NULL,
  ajuste             TEXT    NULL,
  fecha_hora         TEXT    NOT NULL
);
