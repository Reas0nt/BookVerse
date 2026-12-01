# Avance #4 - Semana 15: Base de datos y Registro Histórico de Condiciones Ambientales

Prototipo de BookVerse para el Avance #4 y la evaluación práctica de la semana 16.
Cubre los requerimientos de base de datos y registro histórico, el microcontrolador
que alimenta la base, y el módulo RF-13 de evaluación y ajuste.

## Alcance

| Parte | Qué incluye |
|---|---|
| Base de datos | SQLite con el esquema RF-11 traducido (`mvp/schema.sql`) y datos de ejemplo (`mvp/seed.sql`). |
| Registro histórico | API Flask (`mvp/app.py`) y página de historial con filtros, resumen, alertas y exportación CSV. |
| Microcontrolador | Sketch ESP32 con DHT22 y sensor de presencia, y simulador en Python sin hardware. |
| RF-13 | Pruebas de funcionamiento, resultados, desviaciones, observaciones y ajustes (`mvp/rf13.py`). |
| Documentos | Plan de pruebas de integración, informe de avance y presentación de la etapa. |

## Estructura de carpetas

```
semana15-avance4/
├── mvp/                          Backend Flask, SQLite y páginas (ver mvp/README.md)
│   ├── app.py                    Rutas de la API y página de historial
│   ├── rf13.py                   Módulo RF-13 (pruebas, resultados, ajustes)
│   ├── db.py                     Conexión y creación de la base
│   ├── schema.sql / seed.sql     Esquema y datos de ejemplo
│   ├── static/                   index.html, evaluacion.html, historico.js, evaluacion.js
│   └── tests/                    Pruebas pytest de la API y de RF-13
├── microcontrolador/             ESP32 y simulador (ver microcontrolador/README.md)
│   ├── bookverse_esp32/          Sketch .ino
│   ├── simulador.py              Simulador de la biblioteca estándar
│   └── tests/                    Pruebas pytest del simulador
├── capturas/                     Capturas de la página de historial y de RF-13
├── generar_plan_pruebas.py       Genera Plan_Pruebas_Integracion.docx (ejecuta las pruebas)
├── generar_informe_semana15.py   Genera Informe_Avance4_Semana15.docx
├── generar_presentacion_etapa3.py  Genera Presentacion_Etapa3_BookVerse.pptx
├── generar_capturas.py           Genera las capturas con Microsoft Edge
├── Plan_Pruebas_Integracion.docx
├── Informe_Avance4_Semana15.docx
└── Presentacion_Etapa3_BookVerse.pptx
```

## Ejecutar el MVP

Desde la raíz del repositorio, con el entorno virtual `venv/` (Flask 3.1.3):

```bash
venv/Scripts/python.exe etapa3/semana15-avance4/mvp/app.py
```

Abrir <http://127.0.0.1:5000>. La base se crea en `mvp/instance/bookverse_rf.db` con el
esquema y los datos de ejemplo. Para usar otra ubicación, definir `BOOKVERSE_DB`.

Para cargar lecturas sin hardware, con el servidor en ejecución:

```bash
venv/Scripts/python.exe etapa3/semana15-avance4/microcontrolador/simulador.py --ciclos 24 --seed 7
```

Páginas:

- Registro histórico: <http://127.0.0.1:5000/>
- Evaluación RF-13: <http://127.0.0.1:5000/static/evaluacion.html>

La API completa y sus filtros están en `mvp/README.md`.

## Pruebas

```bash
venv/Scripts/python.exe -m pytest -q -p no:cacheprovider etapa3/semana15-avance4
```

Las pruebas usan bases temporales y no tocan `mvp/instance/`. Las pruebas de integración
PI-01 a PI-06 y las automáticas AUTO-01 a AUTO-05 están descritas en el plan de pruebas.

## Regenerar los documentos

Ejecutar desde la raíz del repositorio, en este orden. Cada script lee la evidencia real
(pruebas, base temporal y capturas), así que los números se actualizan solos.

```bash
venv/Scripts/python.exe etapa3/semana15-avance4/generar_capturas.py
venv/Scripts/python.exe etapa3/semana15-avance4/generar_plan_pruebas.py
venv/Scripts/python.exe etapa3/semana15-avance4/generar_informe_semana15.py
venv/Scripts/python.exe etapa3/semana15-avance4/generar_presentacion_etapa3.py
venv/Scripts/python.exe empaquetar_entregables.py
```

`generar_capturas.py` requiere Microsoft Edge. Si no está instalado, omite las capturas: el informe
se genera sin figuras, pero la presentación necesita `capturas/` y falla sin ellas. El paquete final
queda en `entregables/S15_Etapa3_Avance4_BD_Historico/` (ejecutar `empaquetar_entregables.py`).

## Requisitos de demostración

- `SENSOR_ID_*` en `bookverse_esp32.ino` (T-CEN-01, H-CEN-01, P-CEN-01) debe coincidir con los sensores de
  `mvp/seed.sql` si se cambia la sucursal o los sensores. La compilación del sketch aún no está verificada; la demo usa el simulador.
- La exportación CSV se genera en el navegador y se verifica manualmente (PI-05).
