# MVP - Registro Histórico de Condiciones Ambientales

Prototipo web de BookVerse (Etapa 3, Avance #4). Backend en Flask con SQLite y una página
estática que consume la API. Traduce el esquema RF-11 (MySQL) a SQLite.

## Requisitos

- Python 3.11 o superior con el entorno virtual del proyecto (`venv/`), que ya incluye Flask 3.1.3 y pytest 9.1.1.

## Ejecutar

Desde la raíz del repositorio:

```bash
venv/Scripts/python.exe etapa3/semana15-avance4/mvp/app.py
```

Abrir <http://127.0.0.1:5000>.

La base de datos se crea sola en `mvp/instance/bookverse_rf.db` la primera vez que se
ejecuta, con el esquema (`schema.sql`) y los datos de ejemplo (`seed.sql`). Para usar otra
ubicación, definir la variable de entorno `BOOKVERSE_DB` con la ruta del archivo.

## API

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/sucursales` | Lista de sucursales `[{id, nombre}]`. |
| GET | `/api/sensores?sucursal_id=` | Sensores `[{id, sucursal_id, tipo, ubicacion}]`. |
| POST | `/api/lecturas` | Registra `{sensor_id, valor, fecha_hora}`. Responde 201 `{id, fuera_de_rango}`. Crea una alerta si el valor está fuera de umbral. 400 si es inválida (se registra en `error_insercion`), 409 si está duplicada. |
| GET | `/api/lecturas?sucursal_id=&sensor_id=&tipo=&desde=&hasta=&limite=` | Lecturas más recientes primero. `hasta` es excluyente, `limite` por defecto 500. |
| GET | `/api/historico/resumen?sucursal_id=&sensor_id=&tipo=&desde=&hasta=` | Cantidad, promedio, mínimo, máximo y fuera de rango por tipo. |
| GET | `/api/alertas?sucursal_id=&desde=&hasta=` | Alertas registradas. |
| GET | `/api/errores` | Inserciones fallidas registradas en `error_insercion`. |
| GET | `/` | Página del registro histórico. |

Formato de fecha y hora: `YYYY-MM-DDTHH:MM:SS`. Un filtro inválido responde 400 con `{"error": "..."}`.

## Evaluación y ajuste (RF-13)

Página: <http://127.0.0.1:5000/static/evaluacion.html> (enlace "Evaluación (RF-13)" en la barra superior).

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/pruebas?estado=` | Lista de pruebas de funcionamiento. `estado` debe ser PENDIENTE, APROBADA, DESVIACION o ERROR (400 si no). |
| POST | `/api/pruebas` | Registra `{codigo, descripcion, resultado_esperado}`. Responde 201 `{id}` con estado PENDIENTE. 400 si falta un campo, 409 si el código ya existe. |
| PUT | `/api/pruebas/<id>/resultado` | Registra `{resultado_obtenido, estado, observacion}` con estado APROBADA, DESVIACION o ERROR. DESVIACION y ERROR exigen `observacion` (400). 404 si el id no existe. |
| PUT | `/api/pruebas/<id>/ajuste` | Registra `{ajuste}`. Solo para pruebas en DESVIACION o ERROR (409 en otro caso). |
| GET | `/api/pruebas/resumen` | `{total, aprobadas, desviaciones, errores, pendientes, con_ajuste}`. |
| POST | `/api/pruebas/automaticas` | Ejecuta las pruebas AUTO-01 a AUTO-05 (lectura aceptada, alerta fuera de rango, duplicado rechazado, error registrado, intervalo semiabierto del historial) sobre una base temporal propia, registra cada resultado como prueba `AUTO-n` y responde el resumen. No deja lecturas en la base de la app. |

La tabla `prueba_funcionamiento` se crea con `schema.sql` (idempotente, también en bases ya existentes).
Los casos de integración PI-01 a PI-06 (flujo ESP32/simulador, lectura, alerta, historial y CSV) vienen
como PENDIENTE en `seed.sql`; solo se siembran al crear la base. Para verlos en una base creada antes,
borrar `instance/bookverse_rf.db`.

## Pruebas

```bash
venv/Scripts/python.exe -m pytest etapa3/semana15-avance4/mvp -q
```

Las pruebas usan una base temporal propia (`tmp_path`) y no tocan `instance/`.
