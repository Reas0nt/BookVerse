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

## Pruebas

```bash
venv/Scripts/python.exe -m pytest etapa3/semana15-avance4/mvp -q
```

Las pruebas usan una base temporal propia (`tmp_path`) y no tocan `instance/`.
