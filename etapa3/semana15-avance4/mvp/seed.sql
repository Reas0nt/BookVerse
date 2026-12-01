-- Datos semilla (S3): dos sucursales, tres sensores cada una y umbrales
-- iguales a los de la webapp RF-12 (temperatura 18-24 °C, humedad 40-60 %, personas 0-150).

INSERT INTO sucursal (id, nombre) VALUES (1, 'Sucursal Centro');
INSERT INTO sucursal (id, nombre) VALUES (2, 'Bodega Central');

INSERT INTO sensor (id, sucursal_id, tipo, ubicacion) VALUES
  ('T-CEN-01', 1, 'TEMPERATURA',      'Sala principal'),
  ('H-CEN-01', 1, 'HUMEDAD',          'Sala principal'),
  ('P-CEN-01', 1, 'CONTEO_PERSONAS',  'Acceso principal'),
  ('T-BOD-01', 2, 'TEMPERATURA',      'Bodega, zona A'),
  ('H-BOD-01', 2, 'HUMEDAD',          'Bodega, zona A'),
  ('P-BOD-01', 2, 'CONTEO_PERSONAS',  'Acceso de carga');

INSERT INTO umbral (sucursal_id, tipo, minimo, maximo) VALUES
  (1, 'TEMPERATURA',     18, 24),
  (1, 'HUMEDAD',         40, 60),
  (1, 'CONTEO_PERSONAS',  0, 150),
  (2, 'TEMPERATURA',     18, 24),
  (2, 'HUMEDAD',         40, 60),
  (2, 'CONTEO_PERSONAS',  0, 150);

-- RF-13: pruebas de integración del flujo completo (pendientes de ejecución).
INSERT INTO prueba_funcionamiento (codigo, descripcion, resultado_esperado, estado, fecha_hora) VALUES
  ('PI-01', 'ESP32 o simulador envía una lectura a POST /api/lecturas', 'Respuesta 201 con id de la lectura', 'PENDIENTE', '2026-12-01T00:00:00'),
  ('PI-02', 'La lectura enviada queda almacenada en la base de datos', 'Una fila nueva en lectura con sensor, valor y fecha_hora enviados', 'PENDIENTE', '2026-12-01T00:00:00'),
  ('PI-03', 'Un valor fuera de umbral genera una alerta', 'Una alerta FUERA_DE_RANGO vinculada a la lectura', 'PENDIENTE', '2026-12-01T00:00:00'),
  ('PI-04', 'La página de historial filtra por sucursal, tipo y rango de fechas', 'Solo se muestran lecturas dentro del filtro, con intervalo semiabierto', 'PENDIENTE', '2026-12-01T00:00:00'),
  ('PI-05', 'La exportación CSV descarga las lecturas filtradas', 'Archivo CSV con encabezado y una fila por lectura mostrada', 'PENDIENTE', '2026-12-01T00:00:00'),
  ('PI-06', 'Una lectura inválida se rechaza y se registra en errores', 'Respuesta 400 y una fila nueva en error_insercion', 'PENDIENTE', '2026-12-01T00:00:00');
