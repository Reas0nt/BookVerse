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
