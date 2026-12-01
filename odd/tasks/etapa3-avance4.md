# etapa3-avance4
Objective: Avance #4 (week 15) "Crear base de datos y Registro Histórico de Condiciones Ambientales" as a working MVP that also covers the week 16 practical evaluation deliverables. Branch: `feat/etapa3-avance4` (based on `feat/etapa3-sello-matriz`). Delivery: ask-on-risk.
Runner: `venv/Scripts/python.exe -m pytest` (Flask 3.1.3, pytest 9.1.1). Writers: haiku. Verifier: opus (user instruction: "escribes en haiku y validas con opus").

## Specs
- S1 Avance #4 guideline (screenshot): "En esta semana se debe comenzar con la implementación del prototipo web. Para ello deben desarrollar la estructura básica del sitio y las funcionalidades principales, en base a los requerimientos funcionales entregados, específicamente: Crear base de datos y Registro Histórico de Condiciones Ambientales. Para finalizar deben codificar estos requerimientos, presentándolos a su docente con el objetivo de recibir retroalimentación y posteriormente cargarlo en su Aula Virtual."
- S2 Week 16 practical evaluation (`etapa3/docs/Pauta_Evaluacion_Practica_Semana16.docx`): "presentar su software operativo, es decir funcionado [...] validando el cumplimiento de cada uno de los requerimientos". Deliverables: "Prototipo de Software (MVP)", "Script de cada uno de los requerimientos.", "Script del microcontrolador.", "Script de la base de datos", "Plan de pruebas de integración", "Presentación de PPT del proyecto". Criteria: "Evalúa complejidad y viabilidad técnica del prototipo web / Construye prototipos web de soluciones tecnológica de mediana complejidad. / Construye Pruebas de funcionamiento".
- S3 Database: SQLite (user: "es todo teorico"), mirroring the RF-11 MySQL schema `etapa3/semana13-avance2/schema_rf11.sql` (tables sucursal, sensor, umbral, lectura with UNIQUE(sensor_id, fecha_hora), alerta, error_insercion). Seed: "Sucursal Centro" and "Bodega Central", each with TEMPERATURA, HUMEDAD and CONTEO_PERSONAS sensors; thresholds 18-24 °C, 40-60 %, 0-150 personas (same as the RF-12 webapp).
- S4 API contract (shared by T1, T2, T3; JSON; dates "YYYY-MM-DDTHH:MM:SS"):
  - `GET /api/sucursales` -> 200 `[{id, nombre}]`
  - `GET /api/sensores?sucursal_id=` -> 200 `[{id, sucursal_id, tipo, ubicacion}]`
  - `POST /api/lecturas` body `{sensor_id, valor, fecha_hora}` -> 201 `{id, fuera_de_rango}`; creates an `alerta` FUERA_DE_RANGO when outside the threshold. Missing/invalid field or unknown sensor -> 400 `{error}` and a row in `error_insercion`. Duplicate (sensor_id, fecha_hora) -> 409 `{error}`.
  - `GET /api/lecturas?sucursal_id=&sensor_id=&tipo=&desde=&hasta=&limite=` (hasta excluded, limite default 500) -> 200 `[{id, sensor_id, tipo, sucursal, valor, fecha_hora, fuera_de_rango}]` newest first. Invalid filter -> 400.
  - `GET /api/historico/resumen` (same filters) -> 200 `[{tipo, cantidad, promedio, minimo, maximo, fuera_de_rango}]`
  - `GET /api/alertas?sucursal_id=&desde=&hasta=` -> 200 list; `GET /api/errores` -> 200 list.
  - `GET /` serves the "Registro Histórico de Condiciones Ambientales" page.
- S5 Microcontroller script: ESP32 sketch reading DHT22 (temperature, humidity) and a presence sensor (people count), posting to `POST /api/lecturas`; plus a Python simulator (stdlib only) for the demo without hardware.
- S6 RF-13 (case): "El sistema debe permitir la evaluación de los resultados obtenidos durante las pruebas de funcionamiento, identificando posibles errores o desviaciones, registrando observaciones y facilitando los ajustes o mejoras correspondientes."
- S7 Documents: integration test plan, Avance 4 report (.docx, same style as `etapa3/semana14-avance3/generar_informe_semana14.py`), project PPT (reuse the approach of `semana11-evaluacion/generar_presentacion.py`), packaging and READMEs. All document content in neutral professional Spanish; code in English.

## Tasks
- T1 (S1, S3, S4) Flask + SQLite backend, API, history page, pytest tests in `etapa3/semana15-avance4/mvp/`. Route: delegated haiku writer A, parallel with T2 (disjoint surface). Status: done (RED ModuleNotFoundError, GREEN 19 passed).
- T2 (S4, S5) `etapa3/semana15-avance4/microcontrolador/` ESP32 sketch + simulator + tests. Route: delegated haiku writer B, parallel with T1. Status: done (RED ModuleNotFoundError, GREEN 17 passed).
- T3 (S4, S6) RF-13 test evaluation module (record test results, deviations, observations, adjustments) on top of T1. Route: delegated haiku writer, after T1. Status: done (RED 25 failed, GREEN 62 passed).
- T4 (S2, S7) Integration test plan, report, PPT, packaging, READMEs. Route: delegated haiku writer (context), after T1-T3. Status: done.
- T5 (S1-S7) Independent opus verification. Status: done (2 blockers + 4 nits fixed, recheck all RESOLVED).

## Log
- L1 (2026-12-01) User shared the Avance #4 screenshot ("entonces esto ??"), then `IEI-094_E3_S16_3_7_Evaluacion practica.docx` ("revisa esto"), then: "dale, es todo teorico, asi que mandale, escribes en haiku y validas con opus".
- L2 Finding: the Avance #4 topic does not match the case's RF-13 ("Evaluación y ajuste..."); the week 15 README assumed RF-13. Plan: one MVP covers Avance #4 and week 16. Installed `requirements-dev.txt` in the Windows venv.
- L3 T1+T2 done. Parent: fixed dark-mode button contrast (on-accent token). End-to-end: server on temp DB + simulator, 18 readings created, 0 rejected, resumen OK (2 temperature out of range). Server stopped by PID.
- L4 T3 done: rf13.py blueprint, prueba_funcionamiento table, PI-01..06 seeded, AUTO-01..05 automatic checks on an isolated DB, evaluacion page. Suite 62 passed (parent re-run).
- L5 T4 done: screenshots (headless Edge), integration test plan, report, 12-slide PPT, README, S15 packaging (no .db). Parent: aligned sketch SENSOR_ID_* with seed (T-CEN-01, H-CEN-01, P-CEN-01) and updated the report note; repackaged OK. PI-05 (CSV export) stays manual.
- L6 Opus review: 2 blockers (dates without leading zeros accepted; documents contradicting themselves and claiming an Arduino IDE compile) + 4 nits (valor overflow 500, limite 500, .ino 409 double count, syncTime after reconnect). One correction batch by the haiku writers with RED->GREEN regression tests; recheck all RESOLVED. New nit (rejected readings logged with valor 0.0) fixed inline by parent with RED->GREEN. Suite 66 passed.
- L7 Continuation review (Gemini + Flash): verified 4411ec1 end-to-end (live API, simulator, RF-13, docs); found stale `entregables/` and 64-bit SQLite integer overflow on `sucursal_id` (500) and RF-13 `prueba_id` (500). Fixed with `MAX_SQLITE_INT` bounds (`400`/`404`) + RED->GREEN regression tests, regenerated docs, repackaged `entregables/` (75 files, no `.db`). Suite 71 passed.
