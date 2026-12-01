import math
import sqlite3
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from db import close_db, get_db, init_db, resolve_db_path
from rf13 import asegurar_esquema, crear_blueprint

STATIC_DIR = Path(__file__).resolve().parent / "static"
FECHA_FORMAT = "%Y-%m-%dT%H:%M:%S"
DEFAULT_LIMITE = 500
MAX_LIMITE = 10000
MAX_SQLITE_INT = (1 << 63) - 1
TIPOS = ("TEMPERATURA", "HUMEDAD", "CONTEO_PERSONAS")


class ValidationError(Exception):
    pass


def parse_fecha(value, field):
    if not isinstance(value, str):
        raise ValidationError(f"'{field}' debe ser texto con formato YYYY-MM-DDTHH:MM:SS.")
    try:
        parsed = datetime.strptime(value, FECHA_FORMAT)
    except ValueError:
        raise ValidationError(f"'{field}' no tiene el formato YYYY-MM-DDTHH:MM:SS.")
    # strptime acepta ceros omitidos ("2026-11-3T9:5:7"); la comparación de texto exige formato exacto.
    if parsed.strftime(FECHA_FORMAT) != value:
        raise ValidationError(f"'{field}' debe tener el formato exacto YYYY-MM-DDTHH:MM:SS.")
    return value


def parse_valor(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError("'valor' debe ser numérico.")
    try:
        number = float(value)
    except OverflowError:
        raise ValidationError("'valor' está fuera de rango.")
    if not math.isfinite(number):
        raise ValidationError("'valor' debe ser un número finito.")
    return number


def parse_int(value, field, minimo=1, maximo=MAX_SQLITE_INT):
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"'{field}' debe ser un entero.")
    if number < minimo:
        raise ValidationError(f"'{field}' debe ser mayor o igual a {minimo}.")
    if maximo is not None and number > maximo:
        raise ValidationError(f"'{field}' debe ser menor o igual a {maximo}.")
    return number


def parse_filtros(args):
    """Valida los filtros comunes de lecturas y resumen."""
    filtros = {}
    if "sucursal_id" in args:
        filtros["sucursal_id"] = parse_int(args["sucursal_id"], "sucursal_id")
    if "sensor_id" in args:
        filtros["sensor_id"] = args["sensor_id"]
    if "tipo" in args:
        if args["tipo"] not in TIPOS:
            raise ValidationError("'tipo' no es un tipo de sensor válido.")
        filtros["tipo"] = args["tipo"]
    if "desde" in args:
        filtros["desde"] = parse_fecha(args["desde"], "desde")
    if "hasta" in args:
        filtros["hasta"] = parse_fecha(args["hasta"], "hasta")
    return filtros


def build_where(filtros):
    """Construye la cláusula WHERE parametrizada sobre lectura l, sensor s y sucursal su."""
    clausulas, params = [], []
    if "sucursal_id" in filtros:
        clausulas.append("s.sucursal_id = ?")
        params.append(filtros["sucursal_id"])
    if "sensor_id" in filtros:
        clausulas.append("l.sensor_id = ?")
        params.append(filtros["sensor_id"])
    if "tipo" in filtros:
        clausulas.append("s.tipo = ?")
        params.append(filtros["tipo"])
    if "desde" in filtros:
        clausulas.append("l.fecha_hora >= ?")
        params.append(filtros["desde"])
    if "hasta" in filtros:
        clausulas.append("l.fecha_hora < ?")
        params.append(filtros["hasta"])
    where = (" WHERE " + " AND ".join(clausulas)) if clausulas else ""
    return where, params


FROM_LECTURAS = """
    FROM lectura l
    JOIN sensor s ON s.id = l.sensor_id
    JOIN sucursal su ON su.id = s.sucursal_id
    JOIN umbral u ON u.sucursal_id = s.sucursal_id AND u.tipo = s.tipo
"""

FUERA_RANGO_SQL = "CASE WHEN l.valor < u.minimo OR l.valor > u.maximo THEN 1 ELSE 0 END"


def log_error(db, sensor_id, valor, fecha_hora, mensaje):
    ahora = datetime.now().strftime(FECHA_FORMAT)
    db.execute(
        """
        INSERT INTO error_insercion
            (sensor_id, valor, fecha_hora_lectura, mensaje, intentos, fecha_hora_error)
        VALUES (?, ?, ?, ?, 1, ?)
        """,
        (sensor_id, valor, fecha_hora, mensaje[:200], ahora),
    )
    db.commit()


def create_app(db_path=None):
    resolved = resolve_db_path(db_path)
    init_db(resolved)
    asegurar_esquema(resolved)

    app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="/static")
    app.config["DB_PATH"] = str(resolved)
    app.teardown_appcontext(close_db)
    app.register_blueprint(crear_blueprint(create_app))

    @app.get("/")
    def index():
        return send_from_directory(STATIC_DIR, "index.html")

    @app.get("/api/sucursales")
    def listar_sucursales():
        rows = get_db().execute("SELECT id, nombre FROM sucursal ORDER BY id").fetchall()
        return jsonify([dict(r) for r in rows])

    @app.get("/api/sensores")
    def listar_sensores():
        try:
            params, where = [], ""
            if "sucursal_id" in request.args:
                sucursal_id = parse_int(request.args["sucursal_id"], "sucursal_id")
                where, params = " WHERE sucursal_id = ?", [sucursal_id]
        except ValidationError as exc:
            return jsonify(error=str(exc)), 400
        rows = get_db().execute(
            "SELECT id, sucursal_id, tipo, ubicacion FROM sensor" + where + " ORDER BY id",
            params,
        ).fetchall()
        return jsonify([dict(r) for r in rows])

    @app.post("/api/lecturas")
    def registrar_lectura():
        db = get_db()
        datos = request.get_json(silent=True)
        if not isinstance(datos, dict):
            datos = {}
        sensor_id = datos.get("sensor_id")
        valor = datos.get("valor")
        fecha_hora = datos.get("fecha_hora")
        etiqueta_sensor = sensor_id if isinstance(sensor_id, str) and sensor_id else "desconocido"
        fecha_registro = fecha_hora if isinstance(fecha_hora, str) else ""

        def rechazar(mensaje, valor_registro=0.0):
            # Keep the received value when it parsed; 0.0 only when it was invalid.
            log_error(db, etiqueta_sensor, valor_registro, fecha_registro, mensaje)
            return jsonify(error=mensaje), 400

        if not isinstance(sensor_id, str) or not sensor_id:
            return rechazar("'sensor_id' es obligatorio.")
        try:
            valor = parse_valor(valor)
        except ValidationError as exc:
            return rechazar(str(exc))
        try:
            parse_fecha(fecha_hora, "fecha_hora")
        except ValidationError as exc:
            return rechazar(str(exc), valor)

        umbral = db.execute(
            """
            SELECT u.minimo, u.maximo, s.sucursal_id
              FROM sensor s
              JOIN umbral u ON u.sucursal_id = s.sucursal_id AND u.tipo = s.tipo
             WHERE s.id = ?
            """,
            (sensor_id,),
        ).fetchone()
        if umbral is None:
            return rechazar(f"Sensor desconocido: {sensor_id}.", valor)

        fuera = valor < umbral["minimo"] or valor > umbral["maximo"]
        try:
            cursor = db.execute(
                "INSERT INTO lectura (sensor_id, valor, fecha_hora) VALUES (?, ?, ?)",
                (sensor_id, valor, fecha_hora),
            )
            lectura_id = cursor.lastrowid
            if fuera:
                mensaje = (
                    f"Valor {valor} fuera del rango {umbral['minimo']}-{umbral['maximo']} "
                    f"en {sensor_id}."
                )
                db.execute(
                    """
                    INSERT INTO alerta (sensor_id, lectura_id, tipo, mensaje, fecha_hora)
                    VALUES (?, ?, 'FUERA_DE_RANGO', ?, ?)
                    """,
                    (sensor_id, lectura_id, mensaje, fecha_hora),
                )
            db.commit()
        except sqlite3.IntegrityError:
            db.rollback()
            return jsonify(error="Lectura duplicada para este sensor y fecha_hora."), 409

        return jsonify(id=lectura_id, fuera_de_rango=fuera), 201

    @app.get("/api/lecturas")
    def listar_lecturas():
        try:
            filtros = parse_filtros(request.args)
            limite = parse_int(request.args.get("limite", DEFAULT_LIMITE), "limite", maximo=MAX_LIMITE)
        except ValidationError as exc:
            return jsonify(error=str(exc)), 400
        where, params = build_where(filtros)
        rows = get_db().execute(
            f"""
            SELECT l.id, l.sensor_id, s.tipo, su.nombre AS sucursal, l.valor,
                   l.fecha_hora, {FUERA_RANGO_SQL} AS fuera_de_rango
            {FROM_LECTURAS}{where}
             ORDER BY l.fecha_hora DESC, l.id DESC
             LIMIT ?
            """,
            params + [limite],
        ).fetchall()
        return jsonify(
            [dict(r, fuera_de_rango=bool(r["fuera_de_rango"])) for r in rows]
        )

    @app.get("/api/historico/resumen")
    def resumen_historico():
        try:
            filtros = parse_filtros(request.args)
        except ValidationError as exc:
            return jsonify(error=str(exc)), 400
        where, params = build_where(filtros)
        rows = get_db().execute(
            f"""
            SELECT s.tipo,
                   COUNT(*) AS cantidad,
                   ROUND(AVG(l.valor), 2) AS promedio,
                   MIN(l.valor) AS minimo,
                   MAX(l.valor) AS maximo,
                   SUM({FUERA_RANGO_SQL}) AS fuera_de_rango
            {FROM_LECTURAS}{where}
             GROUP BY s.tipo
             ORDER BY s.tipo
            """,
            params,
        ).fetchall()
        return jsonify([dict(r) for r in rows])

    @app.get("/api/alertas")
    def listar_alertas():
        try:
            filtros = {}
            if "sucursal_id" in request.args:
                filtros["sucursal_id"] = parse_int(request.args["sucursal_id"], "sucursal_id")
            if "desde" in request.args:
                filtros["desde"] = parse_fecha(request.args["desde"], "desde")
            if "hasta" in request.args:
                filtros["hasta"] = parse_fecha(request.args["hasta"], "hasta")
        except ValidationError as exc:
            return jsonify(error=str(exc)), 400
        clausulas, params = [], []
        if "sucursal_id" in filtros:
            clausulas.append("s.sucursal_id = ?")
            params.append(filtros["sucursal_id"])
        if "desde" in filtros:
            clausulas.append("a.fecha_hora >= ?")
            params.append(filtros["desde"])
        if "hasta" in filtros:
            clausulas.append("a.fecha_hora < ?")
            params.append(filtros["hasta"])
        where = (" WHERE " + " AND ".join(clausulas)) if clausulas else ""
        rows = get_db().execute(
            f"""
            SELECT a.id, a.sensor_id, a.lectura_id, a.tipo, a.mensaje, a.fecha_hora
              FROM alerta a
              JOIN sensor s ON s.id = a.sensor_id
            {where}
             ORDER BY a.fecha_hora DESC, a.id DESC
            """,
            params,
        ).fetchall()
        return jsonify([dict(r) for r in rows])

    @app.get("/api/errores")
    def listar_errores():
        rows = get_db().execute(
            """
            SELECT id, sensor_id, valor, fecha_hora_lectura, mensaje, intentos, fecha_hora_error
              FROM error_insercion
             ORDER BY id DESC
            """
        ).fetchall()
        return jsonify([dict(r) for r in rows])

    return app


if __name__ == "__main__":
    create_app().run(port=5000, debug=False)
