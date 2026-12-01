"""Tests del simulador de microcontrolador (solo stdlib + pytest)."""

import json
import random
import re
import sys
import threading
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import simulador  # noqa: E402

SENSORES_FAKE = [
    {"id": 1, "sucursal_id": 1, "tipo": "TEMPERATURA", "ubicacion": "Sala"},
    {"id": 2, "sucursal_id": 1, "tipo": "HUMEDAD", "ubicacion": "Sala"},
    {"id": 3, "sucursal_id": 1, "tipo": "CONTEO_PERSONAS", "ubicacion": "Acceso"},
]

TIPOS = ["TEMPERATURA", "HUMEDAD", "CONTEO_PERSONAS"]
INICIO = datetime(2026, 1, 1, 0, 0, 0)


def _en_rango_normal(tipo, valor):
    minimo, maximo = {
        "TEMPERATURA": (18.0, 24.0),
        "HUMEDAD": (40.0, 60.0),
        "CONTEO_PERSONAS": (0, 150),
    }[tipo]
    return minimo <= valor <= maximo


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _responder(self, codigo, datos):
        cuerpo = json.dumps(datos).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        if self.path.split("?")[0] == "/api/sensores":
            self._responder(200, SENSORES_FAKE)
        else:
            self._responder(404, {"error": "no encontrado"})

    def do_POST(self):
        if self.path.split("?")[0] != "/api/lecturas":
            return self._responder(404, {"error": "no encontrado"})
        largo = int(self.headers.get("Content-Length", 0))
        try:
            datos = json.loads(self.rfile.read(largo) or b"{}")
        except json.JSONDecodeError:
            return self._responder(400, {"error": "json invalido"})
        servidor = self.server
        campos = ("sensor_id", "valor", "fecha_hora")
        if not all(c in datos for c in campos) or datos["sensor_id"] in servidor.rechazados:
            return self._responder(400, {"error": "payload invalido"})
        clave = (datos["sensor_id"], datos["fecha_hora"])
        if clave in servidor.vistos:
            return self._responder(409, {"error": "lectura duplicada"})
        servidor.vistos.add(clave)
        servidor.recibidas.append(datos)
        return self._responder(201, {"id": len(servidor.recibidas), "fuera_de_rango": False})


@pytest.fixture
def servidor():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    srv.vistos = set()
    srv.rechazados = set()
    srv.recibidas = []
    hilo = threading.Thread(target=srv.serve_forever, daemon=True)
    hilo.start()
    try:
        yield srv
    finally:
        srv.shutdown()
        srv.server_close()


def _url(srv):
    return f"http://127.0.0.1:{srv.server_address[1]}"


# ---------- funciones puras ----------

@pytest.mark.parametrize("tipo", TIPOS)
def test_valor_sin_anomalia_queda_en_rango(tipo):
    for seed in range(200):
        valor = simulador.generar_valor(tipo, random.Random(seed), anomalia=False)
        assert _en_rango_normal(tipo, valor), (tipo, seed, valor)


@pytest.mark.parametrize("tipo", TIPOS)
def test_valor_forzado_con_anomalia_queda_fuera_de_rango(tipo):
    for seed in range(200):
        valor = simulador.generar_valor(tipo, random.Random(seed), anomalia=True)
        assert not _en_rango_normal(tipo, valor), (tipo, seed, valor)


def test_tipo_desconocido_lanza_error():
    with pytest.raises(ValueError):
        simulador.generar_valor("PRESION", random.Random(0), anomalia=False)


def test_payload_tiene_claves_y_formato_de_fecha():
    fecha = datetime(2026, 3, 14, 9, 5, 7)
    payload = simulador.construir_payload(2, 22.5, fecha)
    assert set(payload) == {"sensor_id", "valor", "fecha_hora"}
    assert payload["sensor_id"] == 2
    assert payload["valor"] == 22.5
    assert payload["fecha_hora"] == "2026-03-14T09:05:07"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", payload["fecha_hora"])


def test_secuencia_fechas_horaria_y_ordenada():
    fechas = simulador.generar_secuencia_fechas(INICIO, 5)
    assert len(fechas) == 5
    assert fechas[0] == INICIO
    for anterior, siguiente in zip(fechas, fechas[1:]):
        assert siguiente - anterior == timedelta(hours=1)
    assert fechas == sorted(fechas)


def test_lote_determinista_con_mismo_seed():
    sensores = SENSORES_FAKE
    lote_a = simulador.generar_lote(sensores, INICIO, 0.5, random.Random(7))
    lote_b = simulador.generar_lote(sensores, INICIO, 0.5, random.Random(7))
    assert lote_a == lote_b


def test_lote_sin_anomalias_queda_en_rango():
    tipos = {s["id"]: s["tipo"] for s in SENSORES_FAKE}
    for seed in range(50):
        lote = simulador.generar_lote(SENSORES_FAKE, INICIO, 0.0, random.Random(seed))
        for payload in lote:
            assert _en_rango_normal(tipos[payload["sensor_id"]], payload["valor"])


def test_lote_con_probabilidad_uno_es_todo_anomalo():
    tipos = {s["id"]: s["tipo"] for s in SENSORES_FAKE}
    for seed in range(50):
        lote = simulador.generar_lote(SENSORES_FAKE, INICIO, 1.0, random.Random(seed))
        for payload in lote:
            assert not _en_rango_normal(tipos[payload["sensor_id"]], payload["valor"])


def test_parseo_de_argumentos_por_defecto():
    args = simulador.parsear_argumentos([])
    assert args.url == "http://127.0.0.1:5000"
    assert args.ciclos == 24
    assert args.intervalo == 0
    assert args.anomalias == 0.1
    assert args.inicio is None
    assert args.seed is None


def test_help_termina_sin_error(capsys):
    with pytest.raises(SystemExit) as salida:
        simulador.parsear_argumentos(["--help"])
    assert salida.value.code == 0
    assert "--anomalias" in capsys.readouterr().out


def test_enviar_lectura_a_puerto_cerrado_es_error_de_red():
    payload = simulador.construir_payload(1, 20.0, INICIO)
    assert simulador.enviar_lectura("http://127.0.0.1:1", payload) == "errores_red"


# ---------- bucle principal contra servidor falso ----------

def test_ejecucion_crea_y_luego_marca_duplicadas(servidor, capsys):
    argumentos = ["--url", _url(servidor), "--ciclos", "3", "--inicio", "2026-01-01T00:00:00", "--seed", "42"]

    assert simulador.main(argumentos) == 0
    salida = capsys.readouterr().out
    assert "creadas: 9" in salida
    assert "duplicadas: 0" in salida
    assert "rechazadas: 0" in salida
    assert "errores de red: 0" in salida
    assert len(servidor.recibidas) == 9

    assert simulador.main(argumentos) == 0
    salida = capsys.readouterr().out
    assert "creadas: 0" in salida
    assert "duplicadas: 9" in salida


def test_lecturas_rechazadas_por_servidor_se_cuentan(servidor, capsys):
    servidor.rechazados = {3}
    argumentos = ["--url", _url(servidor), "--ciclos", "2", "--inicio", "2026-01-01T00:00:00", "--seed", "1"]

    assert simulador.main(argumentos) == 0
    salida = capsys.readouterr().out
    assert "creadas: 4" in salida
    assert "rechazadas: 2" in salida
    assert "duplicadas: 0" in salida
