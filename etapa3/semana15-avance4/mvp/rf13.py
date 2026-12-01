"""RF-13 - Evaluación y ajuste del sistema.

Registra pruebas de funcionamiento, su resultado (desviaciones o errores con observación)
y los ajustes posteriores. Las pruebas automáticas recorren el flujo real de la API sobre
una base temporal separada, de modo que no dejan lecturas sintéticas en la base de la app.
"""
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path

from flask import Blueprint, jsonify, request

from db import SCHEMA_FILE, connect, get_db

FECHA_FORMAT = "%Y-%m-%dT%H:%M:%S"
ESTADOS = ("PENDIENTE", "APROBADA", "DESVIACION", "ERROR")
ESTADOS_RESULTADO = ("APROBADA", "DESVIACION", "ERROR")
ESTADOS_CON_OBSERVACION = ("DESVIACION", "ERROR")
ESTADOS_AJUSTABLES = ("DESVIACION", "ERROR")
LIMITES = {"codigo": 20, "descripcion": 300, "resultado_esperado": 300}
MAX_SQLITE_INT = (1 << 63) - 1
COLUMNAS = (
    "id, codigo, descripcion, resultado_esperado, resultado_obtenido, "
    "estado, observacion, ajuste, fecha_hora"
)
RESUMEN_SQL = """
    SELECT COUNT(*) AS total,
           COALESCE(SUM(estado = 'APROBADA'), 0) AS aprobadas,
           COALESCE(SUM(estado = 'DESVIACION'), 0) AS desviaciones,
           COALESCE(SUM(estado = 'ERROR'), 0) AS errores,
           COALESCE(SUM(estado = 'PENDIENTE'), 0) AS pendientes,
           COALESCE(SUM(ajuste IS NOT NULL), 0) AS con_ajuste
      FROM prueba_funcionamiento
"""


def ahora():
    return datetime.now().strftime(FECHA_FORMAT)


def asegurar_esquema(db_path):
    """Aplica schema.sql (idempotente) para que bases creadas antes de RF-13 reciban la tabla."""
    conn = connect(db_path)
    try:
        conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()


def _texto(datos, campo):
    """Devuelve el texto sin espacios de un campo, o None si falta, no es texto o está vacío."""
    valor = datos.get(campo)
    if not isinstance(valor, str) or not valor.strip():
        return None
    return valor.strip()


def _buscar(db, prueba_id):
    if prueba_id > MAX_SQLITE_INT:
        return None
    return db.execute(
        f"SELECT {COLUMNAS} FROM prueba_funcionamiento WHERE id = ?", (prueba_id,)
    ).fetchone()


def _resumen(db):
    return dict(db.execute(RESUMEN_SQL).fetchone())


def _lectura(sensor_id, valor, fecha_hora):
    return {"sensor_id": sensor_id, "valor": valor, "fecha_hora": fecha_hora}


def _verificar_lectura_aceptada(client):
    resp = client.post("/api/lecturas", json=_lectura("T-CEN-01", 22.5, "2026-11-20T10:00:00"))
    ok = resp.status_code == 201 and resp.get_json()["fuera_de_rango"] is False
    return ok, f"HTTP {resp.status_code}, fuera_de_rango={resp.get_json().get('fuera_de_rango')}"


def _verificar_alerta_fuera_de_rango(client):
    resp = client.post("/api/lecturas", json=_lectura("T-CEN-01", 30, "2026-11-20T10:05:00"))
    alertas = client.get("/api/alertas").get_json()
    ok = (
        resp.status_code == 201
        and resp.get_json()["fuera_de_rango"] is True
        and [a["tipo"] for a in alertas] == ["FUERA_DE_RANGO"]
    )
    return ok, f"HTTP {resp.status_code}, alertas={len(alertas)}"


def _verificar_duplicado_rechazado(client):
    resp = client.post("/api/lecturas", json=_lectura("T-CEN-01", 22.5, "2026-11-20T10:00:00"))
    return resp.status_code == 409, f"HTTP {resp.status_code}"


def _verificar_error_registrado(client):
    antes = len(client.get("/api/errores").get_json())
    resp = client.post("/api/lecturas", json=_lectura("T-CEN-01", "abc", "2026-11-20T10:10:00"))
    despues = len(client.get("/api/errores").get_json())
    ok = resp.status_code == 400 and despues == antes + 1
    return ok, f"HTTP {resp.status_code}, errores {antes}->{despues}"


def _verificar_intervalo_semiabierto(client):
    resp = client.get(
        "/api/lecturas?sensor_id=T-CEN-01"
        "&desde=2026-11-20T10:00:00&hasta=2026-11-20T10:05:00"
    )
    fechas = [fila["fecha_hora"] for fila in resp.get_json()]
    ok = resp.status_code == 200 and fechas == ["2026-11-20T10:00:00"]
    return ok, f"HTTP {resp.status_code}, fechas={fechas}"


PRUEBAS_AUTOMATICAS = (
    (
        "AUTO-01",
        "Lectura dentro de umbral es aceptada",
        "201 con fuera_de_rango false",
        _verificar_lectura_aceptada,
    ),
    (
        "AUTO-02",
        "Lectura fuera de umbral crea una alerta FUERA_DE_RANGO",
        "201 con fuera_de_rango true y una alerta registrada",
        _verificar_alerta_fuera_de_rango,
    ),
    (
        "AUTO-03",
        "Lectura duplicada para el mismo sensor e instante es rechazada",
        "409 Conflict",
        _verificar_duplicado_rechazado,
    ),
    (
        "AUTO-04",
        "Lectura inválida responde 400 y queda en errores de inserción",
        "400 y una fila nueva en error_insercion",
        _verificar_error_registrado,
    ),
    (
        "AUTO-05",
        "Filtro de historial usa intervalo semiabierto (desde incluido, hasta excluido)",
        "Solo la lectura de las 10:00 con desde=10:00 y hasta=10:05",
        _verificar_intervalo_semiabierto,
    ),
)


def _ejecutar_automaticas(db, make_app):
    """Ejecuta las pruebas sobre una base temporal y registra cada resultado como prueba AUTO-n."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as carpeta:
        client = make_app(Path(carpeta) / "automaticas.db").test_client()
        resultados = []
        for codigo, descripcion, esperado, verificar in PRUEBAS_AUTOMATICAS:
            try:
                ok, detalle = verificar(client)
            except Exception as exc:  # un fallo inesperado queda registrado como ERROR
                ok, detalle = False, f"Excepción: {exc}"
            resultados.append((codigo, descripcion, esperado, ok, detalle))

    for codigo, descripcion, esperado, ok, detalle in resultados:
        db.execute(
            """
            INSERT INTO prueba_funcionamiento
                (codigo, descripcion, resultado_esperado, resultado_obtenido,
                 estado, observacion, fecha_hora)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (codigo) DO UPDATE SET
                resultado_obtenido = excluded.resultado_obtenido,
                estado = excluded.estado,
                observacion = excluded.observacion,
                fecha_hora = excluded.fecha_hora
            """,
            (
                codigo,
                descripcion,
                esperado,
                detalle,
                "APROBADA" if ok else "ERROR",
                None if ok else detalle,
                ahora(),
            ),
        )
    db.commit()


def crear_blueprint(make_app):
    """Devuelve el blueprint RF-13. make_app es la factoría de la app (para las pruebas automáticas)."""
    bp = Blueprint("rf13", __name__)

    @bp.get("/api/pruebas")
    def listar_pruebas():
        if "estado" in request.args and request.args["estado"] not in ESTADOS:
            return jsonify(error="'estado' no es un estado válido."), 400
        where, params = "", []
        if "estado" in request.args:
            where, params = " WHERE estado = ?", [request.args["estado"]]
        rows = get_db().execute(
            f"SELECT {COLUMNAS} FROM prueba_funcionamiento{where} ORDER BY id", params
        ).fetchall()
        return jsonify([dict(r) for r in rows])

    @bp.post("/api/pruebas")
    def registrar_prueba():
        db = get_db()
        datos = request.get_json(silent=True)
        if not isinstance(datos, dict):
            datos = {}
        valores = {campo: _texto(datos, campo) for campo in LIMITES}
        faltantes = [campo for campo, valor in valores.items() if valor is None]
        if faltantes:
            return jsonify(error=f"Campos obligatorios: {', '.join(faltantes)}."), 400
        largos = [campo for campo, valor in valores.items() if len(valor) > LIMITES[campo]]
        if largos:
            return jsonify(error=f"Campos demasiado largos: {', '.join(largos)}."), 400
        try:
            cursor = db.execute(
                """
                INSERT INTO prueba_funcionamiento
                    (codigo, descripcion, resultado_esperado, estado, fecha_hora)
                VALUES (?, ?, ?, 'PENDIENTE', ?)
                """,
                (valores["codigo"], valores["descripcion"], valores["resultado_esperado"], ahora()),
            )
            db.commit()
        except sqlite3.IntegrityError:
            db.rollback()
            return jsonify(error=f"Ya existe una prueba con código {valores['codigo']}."), 409
        return jsonify(id=cursor.lastrowid), 201

    @bp.put("/api/pruebas/<int:prueba_id>/resultado")
    def registrar_resultado(prueba_id):
        db = get_db()
        if _buscar(db, prueba_id) is None:
            return jsonify(error="Prueba no encontrada."), 404
        datos = request.get_json(silent=True)
        if not isinstance(datos, dict):
            datos = {}
        resultado = _texto(datos, "resultado_obtenido")
        estado = datos.get("estado")
        observacion = _texto(datos, "observacion")
        if resultado is None:
            return jsonify(error="'resultado_obtenido' es obligatorio."), 400
        if estado not in ESTADOS_RESULTADO:
            return jsonify(error="'estado' debe ser APROBADA, DESVIACION o ERROR."), 400
        if estado in ESTADOS_CON_OBSERVACION and observacion is None:
            return jsonify(error="'observacion' es obligatoria para DESVIACION o ERROR."), 400
        db.execute(
            """
            UPDATE prueba_funcionamiento
               SET resultado_obtenido = ?, estado = ?, observacion = ?, fecha_hora = ?
             WHERE id = ?
            """,
            (resultado, estado, observacion, ahora(), prueba_id),
        )
        db.commit()
        return jsonify(dict(_buscar(db, prueba_id)))

    @bp.put("/api/pruebas/<int:prueba_id>/ajuste")
    def registrar_ajuste(prueba_id):
        db = get_db()
        fila = _buscar(db, prueba_id)
        if fila is None:
            return jsonify(error="Prueba no encontrada."), 404
        datos = request.get_json(silent=True)
        if not isinstance(datos, dict):
            datos = {}
        ajuste = _texto(datos, "ajuste")
        if ajuste is None:
            return jsonify(error="'ajuste' es obligatorio."), 400
        if fila["estado"] not in ESTADOS_AJUSTABLES:
            return jsonify(error="Solo se puede ajustar una prueba en DESVIACION o ERROR."), 409
        db.execute(
            "UPDATE prueba_funcionamiento SET ajuste = ?, fecha_hora = ? WHERE id = ?",
            (ajuste, ahora(), prueba_id),
        )
        db.commit()
        return jsonify(dict(_buscar(db, prueba_id)))

    @bp.get("/api/pruebas/resumen")
    def resumen_pruebas():
        return jsonify(_resumen(get_db()))

    @bp.post("/api/pruebas/automaticas")
    def ejecutar_pruebas_automaticas():
        db = get_db()
        _ejecutar_automaticas(db, make_app)
        return jsonify(_resumen(db))

    return bp
