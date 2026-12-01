import sqlite3
import sys
from pathlib import Path

import pytest

MVP_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MVP_DIR))

from app import create_app  # noqa: E402


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "t.db"


@pytest.fixture
def client(db_path):
    app = create_app(db_path)
    app.config["TESTING"] = True
    return app.test_client()


def query(db_path, sql, params=()):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def lectura(sensor_id="T-CEN-01", valor=22.5, fecha_hora="2026-11-20T10:00:00"):
    return {"sensor_id": sensor_id, "valor": valor, "fecha_hora": fecha_hora}


def test_lista_sucursales(client):
    resp = client.get("/api/sucursales")

    assert resp.status_code == 200
    assert resp.get_json() == [
        {"id": 1, "nombre": "Sucursal Centro"},
        {"id": 2, "nombre": "Bodega Central"},
    ]


def test_lista_sensores_por_sucursal(client):
    resp = client.get("/api/sensores?sucursal_id=1")

    assert resp.status_code == 200
    body = resp.get_json()
    assert {s["id"] for s in body} == {"T-CEN-01", "H-CEN-01", "P-CEN-01"}
    assert all(s["sucursal_id"] == 1 for s in body)
    assert set(body[0]) == {"id", "sucursal_id", "tipo", "ubicacion"}


def test_post_lectura_valida_responde_201_y_persiste(client, db_path):
    resp = client.post("/api/lecturas", json=lectura())

    assert resp.status_code == 201
    body = resp.get_json()
    assert body["fuera_de_rango"] is False
    assert isinstance(body["id"], int)
    assert query(
        db_path,
        "SELECT sensor_id, valor, fecha_hora FROM lectura WHERE id = ?",
        (body["id"],),
    ) == [{"sensor_id": "T-CEN-01", "valor": 22.5, "fecha_hora": "2026-11-20T10:00:00"}]
    assert query(db_path, "SELECT id FROM alerta") == []


def test_lectura_fuera_de_rango_crea_alerta(client, db_path):
    resp = client.post("/api/lecturas", json=lectura(valor=30))

    assert resp.status_code == 201
    body = resp.get_json()
    assert body["fuera_de_rango"] is True
    assert query(db_path, "SELECT tipo, lectura_id, sensor_id FROM alerta") == [
        {"tipo": "FUERA_DE_RANGO", "lectura_id": body["id"], "sensor_id": "T-CEN-01"}
    ]
    alertas = client.get("/api/alertas").get_json()
    assert len(alertas) == 1
    assert alertas[0]["tipo"] == "FUERA_DE_RANGO"


def test_lectura_invalida_responde_400_y_registra_error(client, db_path):
    resp = client.post("/api/lecturas", json=lectura(valor="abc"))

    assert resp.status_code == 400
    assert "error" in resp.get_json()
    assert query(db_path, "SELECT sensor_id, intentos FROM error_insercion") == [
        {"sensor_id": "T-CEN-01", "intentos": 1}
    ]
    assert query(db_path, "SELECT id FROM lectura") == []
    assert client.get("/api/errores").get_json()[0]["sensor_id"] == "T-CEN-01"

    resp = client.post("/api/lecturas", json={"valor": 1, "fecha_hora": "2026-11-20T10:00:00"})

    assert resp.status_code == 400
    assert "error" in resp.get_json()
    sensores_con_error = [
        row["sensor_id"]
        for row in query(db_path, "SELECT sensor_id FROM error_insercion ORDER BY id")
    ]
    assert sensores_con_error == ["T-CEN-01", "desconocido"]


def test_fecha_hora_con_formato_invalido_responde_400(client, db_path):
    resp = client.post("/api/lecturas", json=lectura(fecha_hora="2026-11-20 10:00"))

    assert resp.status_code == 400
    assert "error" in resp.get_json()
    assert len(query(db_path, "SELECT id FROM error_insercion")) == 1


def test_sensor_desconocido_responde_400(client, db_path):
    resp = client.post("/api/lecturas", json=lectura(sensor_id="X-99"))

    assert resp.status_code == 400
    assert "error" in resp.get_json()
    assert query(db_path, "SELECT sensor_id, valor FROM error_insercion") == [
        {"sensor_id": "X-99", "valor": 22.5}
    ]


def test_duplicado_responde_409(client, db_path):
    assert client.post("/api/lecturas", json=lectura()).status_code == 201

    resp = client.post("/api/lecturas", json=lectura())

    assert resp.status_code == 409
    assert "error" in resp.get_json()
    assert len(query(db_path, "SELECT id FROM lectura")) == 1


def test_filtro_desde_hasta_es_semiabierto(client):
    for hora in ("10", "12", "14"):
        client.post("/api/lecturas", json=lectura(fecha_hora=f"2026-11-20T{hora}:00:00"))

    resp = client.get("/api/lecturas?desde=2026-11-20T10:00:00&hasta=2026-11-20T14:00:00")

    assert resp.status_code == 200
    body = resp.get_json()
    assert [r["fecha_hora"] for r in body] == [
        "2026-11-20T12:00:00",
        "2026-11-20T10:00:00",
    ]
    assert set(body[0]) == {
        "id", "sensor_id", "tipo", "sucursal", "valor", "fecha_hora", "fuera_de_rango",
    }


def test_filtro_tipo(client):
    client.post("/api/lecturas", json=lectura(sensor_id="T-CEN-01"))
    client.post("/api/lecturas", json=lectura(sensor_id="H-CEN-01", valor=50))

    resp = client.get("/api/lecturas?tipo=HUMEDAD")

    assert resp.status_code == 200
    body = resp.get_json()
    assert len(body) == 1
    assert body[0]["tipo"] == "HUMEDAD"
    assert body[0]["sensor_id"] == "H-CEN-01"


def test_limite(client):
    for hora in ("10", "11", "12"):
        client.post("/api/lecturas", json=lectura(fecha_hora=f"2026-11-20T{hora}:00:00"))

    body = client.get("/api/lecturas?limite=2").get_json()

    assert [r["fecha_hora"] for r in body] == [
        "2026-11-20T12:00:00",
        "2026-11-20T11:00:00",
    ]
    assert len(client.get("/api/lecturas").get_json()) == 3


@pytest.mark.parametrize(
    "query_string",
    ["desde=ayer", "hasta=2026-13-01T00:00:00", "sucursal_id=x", "tipo=OTRO"],
)
def test_filtro_invalido_responde_400(client, query_string):
    assert client.get(f"/api/lecturas?{query_string}").status_code == 400
    assert client.get(f"/api/historico/resumen?{query_string}").status_code == 400


@pytest.mark.parametrize("limite", ["abc", "0"])
def test_limite_invalido_responde_400(client, limite):
    assert client.get(f"/api/lecturas?limite={limite}").status_code == 400


def test_resumen_agrega_por_tipo(client):
    client.post("/api/lecturas", json=lectura(valor=20, fecha_hora="2026-11-20T10:00:00"))
    client.post("/api/lecturas", json=lectura(valor=26, fecha_hora="2026-11-20T11:00:00"))

    resp = client.get("/api/historico/resumen?sucursal_id=1")

    assert resp.status_code == 200
    assert resp.get_json() == [
        {
            "tipo": "TEMPERATURA",
            "cantidad": 2,
            "promedio": 23.0,
            "minimo": 20.0,
            "maximo": 26.0,
            "fuera_de_rango": 1,
        }
    ]


def test_get_raiz_sirve_la_pagina(client):
    resp = client.get("/")

    assert resp.status_code == 200
    assert resp.mimetype == "text/html"
    assert "<title>Registro Histórico de Condiciones Ambientales</title>" in resp.get_data(
        as_text=True
    )


def test_fecha_sin_ceros_a_la_izquierda_se_rechaza(client, db_path):
    resp = client.post("/api/lecturas", json=lectura(sensor_id="H-CEN-01", valor=50, fecha_hora="2026-11-3T9:5:7"))

    assert resp.status_code == 400
    assert "error" in resp.get_json()
    assert query(db_path, "SELECT id FROM lectura") == []
    assert len(query(db_path, "SELECT id FROM error_insercion")) == 1

    resp = client.get("/api/lecturas?desde=2026-11-3T00:00:00")

    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_valor_desbordado_responde_400_y_registra_error(client, db_path):
    resp = client.post("/api/lecturas", json=lectura(valor=10**400))

    assert resp.status_code == 400
    assert "error" in resp.get_json()
    assert query(db_path, "SELECT id FROM lectura") == []
    assert query(db_path, "SELECT sensor_id, intentos FROM error_insercion") == [
        {"sensor_id": "T-CEN-01", "intentos": 1}
    ]


@pytest.mark.parametrize("limite", ["99999999999999999999999", "10001"])
def test_limite_fuera_de_rango_responde_400(client, limite):
    resp = client.get(f"/api/lecturas?limite={limite}")

    assert resp.status_code == 400
    assert "error" in resp.get_json()


@pytest.mark.parametrize(
    "ruta",
    [
        "/api/sensores?sucursal_id=99999999999999999999999",
        "/api/lecturas?sucursal_id=99999999999999999999999",
        "/api/historico/resumen?sucursal_id=99999999999999999999999",
        "/api/alertas?sucursal_id=99999999999999999999999",
    ],
)
def test_sucursal_id_desbordado_responde_400(client, ruta):
    resp = client.get(ruta)

    assert resp.status_code == 400
    assert "error" in resp.get_json()
