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
def app(db_path):
    app = create_app(db_path)
    app.config["TESTING"] = True
    return app


@pytest.fixture
def client(app):
    return app.test_client()


def query(db_path, sql, params=()):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def prueba(codigo="PI-99", descripcion="Prueba de prueba", esperado="Resultado esperado"):
    return {"codigo": codigo, "descripcion": descripcion, "resultado_esperado": esperado}


def registrar(client, codigo="PI-99"):
    resp = client.post("/api/pruebas", json=prueba(codigo=codigo))
    assert resp.status_code == 201
    return resp.get_json()["id"]


def id_de(db_path, codigo):
    return query(db_path, "SELECT id FROM prueba_funcionamiento WHERE codigo = ?", (codigo,))[0]["id"]


def test_seed_incluye_pruebas_de_integracion_pendientes(client):
    resp = client.get("/api/pruebas")

    assert resp.status_code == 200
    body = resp.get_json()
    assert [p["codigo"] for p in body] == ["PI-01", "PI-02", "PI-03", "PI-04", "PI-05", "PI-06"]
    assert all(p["estado"] == "PENDIENTE" for p in body)
    assert set(body[0]) == {
        "id", "codigo", "descripcion", "resultado_esperado", "resultado_obtenido",
        "estado", "observacion", "ajuste", "fecha_hora",
    }


def test_lista_filtra_por_estado_y_rechaza_estado_invalido(client, db_path):
    registrar(client)
    client.put(
        f"/api/pruebas/{id_de(db_path, 'PI-01')}/resultado",
        json={"resultado_obtenido": "OK", "estado": "APROBADA", "observacion": ""},
    )

    resp = client.get("/api/pruebas?estado=APROBADA")
    assert resp.status_code == 200
    assert [p["codigo"] for p in resp.get_json()] == ["PI-01"]

    resp = client.get("/api/pruebas?estado=INVENTADO")
    assert resp.status_code == 400
    assert "error" in resp.get_json()


def test_post_prueba_responde_201_y_persiste_pendiente(client, db_path):
    resp = client.post("/api/pruebas", json=prueba())

    assert resp.status_code == 201
    body = resp.get_json()
    assert isinstance(body["id"], int)
    assert query(
        db_path,
        "SELECT codigo, descripcion, resultado_esperado, estado FROM prueba_funcionamiento WHERE id = ?",
        (body["id"],),
    ) == [
        {
            "codigo": "PI-99",
            "descripcion": "Prueba de prueba",
            "resultado_esperado": "Resultado esperado",
            "estado": "PENDIENTE",
        }
    ]


@pytest.mark.parametrize("campo", ["codigo", "descripcion", "resultado_esperado"])
def test_post_prueba_campo_faltante_responde_400(client, db_path, campo):
    datos = prueba()
    del datos[campo]

    resp = client.post("/api/pruebas", json=datos)

    assert resp.status_code == 400
    assert "error" in resp.get_json()
    assert len(query(db_path, "SELECT id FROM prueba_funcionamiento WHERE codigo = 'PI-99'")) == 0


def test_post_prueba_codigo_duplicado_responde_409(client, db_path):
    resp = client.post("/api/pruebas", json=prueba(codigo="PI-01"))

    assert resp.status_code == 409
    assert "error" in resp.get_json()
    assert len(query(db_path, "SELECT id FROM prueba_funcionamiento WHERE codigo = 'PI-01'")) == 1


def test_resultado_aprobada_responde_200_y_persiste(client, db_path):
    pid = id_de(db_path, "PI-02")

    resp = client.put(
        f"/api/pruebas/{pid}/resultado",
        json={"resultado_obtenido": "Lectura almacenada", "estado": "APROBADA", "observacion": None},
    )

    assert resp.status_code == 200
    assert query(
        db_path,
        "SELECT resultado_obtenido, estado, observacion FROM prueba_funcionamiento WHERE id = ?",
        (pid,),
    ) == [{"resultado_obtenido": "Lectura almacenada", "estado": "APROBADA", "observacion": None}]


@pytest.mark.parametrize("estado", ["DESVIACION", "ERROR"])
@pytest.mark.parametrize("observacion", [None, "", "   "])
def test_resultado_desviacion_o_error_exige_observacion(client, db_path, estado, observacion):
    pid = id_de(db_path, "PI-03")
    datos = {"resultado_obtenido": "Alerta no creada", "estado": estado}
    if observacion is not None:
        datos["observacion"] = observacion

    resp = client.put(f"/api/pruebas/{pid}/resultado", json=datos)

    assert resp.status_code == 400
    assert "error" in resp.get_json()
    assert query(
        db_path, "SELECT estado FROM prueba_funcionamiento WHERE id = ?", (pid,)
    ) == [{"estado": "PENDIENTE"}]


def test_resultado_desviacion_con_observacion_responde_200(client, db_path):
    pid = id_de(db_path, "PI-03")

    resp = client.put(
        f"/api/pruebas/{pid}/resultado",
        json={
            "resultado_obtenido": "Alerta no creada",
            "estado": "DESVIACION",
            "observacion": "La alerta aparece con retraso",
        },
    )

    assert resp.status_code == 200
    assert query(
        db_path, "SELECT estado, observacion FROM prueba_funcionamiento WHERE id = ?", (pid,)
    ) == [{"estado": "DESVIACION", "observacion": "La alerta aparece con retraso"}]


def test_resultado_con_estado_invalido_responde_400(client, db_path):
    pid = id_de(db_path, "PI-03")

    resp = client.put(
        f"/api/pruebas/{pid}/resultado",
        json={"resultado_obtenido": "x", "estado": "PENDIENTE", "observacion": "x"},
    )

    assert resp.status_code == 400


def test_resultado_id_desconocido_responde_404(client):
    resp = client.put(
        "/api/pruebas/9999/resultado",
        json={"resultado_obtenido": "x", "estado": "APROBADA"},
    )

    assert resp.status_code == 404
    assert "error" in resp.get_json()


def test_ajuste_en_desviacion_responde_200_y_persiste(client, db_path):
    pid = id_de(db_path, "PI-04")
    client.put(
        f"/api/pruebas/{pid}/resultado",
        json={"resultado_obtenido": "CSV vacío", "estado": "DESVIACION", "observacion": "Falta encabezado"},
    )

    resp = client.put(f"/api/pruebas/{pid}/ajuste", json={"ajuste": "Agregar encabezado al CSV"})

    assert resp.status_code == 200
    assert query(
        db_path, "SELECT ajuste FROM prueba_funcionamiento WHERE id = ?", (pid,)
    ) == [{"ajuste": "Agregar encabezado al CSV"}]


@pytest.mark.parametrize("estado_previo", ["PENDIENTE", "APROBADA"])
def test_ajuste_solo_se_permite_en_desviacion_o_error(client, db_path, estado_previo):
    pid = id_de(db_path, "PI-05")
    if estado_previo == "APROBADA":
        client.put(
            f"/api/pruebas/{pid}/resultado",
            json={"resultado_obtenido": "OK", "estado": "APROBADA"},
        )

    resp = client.put(f"/api/pruebas/{pid}/ajuste", json={"ajuste": "Cambio"})

    assert resp.status_code == 409
    assert "error" in resp.get_json()
    assert query(
        db_path, "SELECT ajuste FROM prueba_funcionamiento WHERE id = ?", (pid,)
    ) == [{"ajuste": None}]


def test_ajuste_vacio_responde_400(client, db_path):
    pid = id_de(db_path, "PI-04")
    client.put(
        f"/api/pruebas/{pid}/resultado",
        json={"resultado_obtenido": "x", "estado": "ERROR", "observacion": "Fallo"},
    )

    resp = client.put(f"/api/pruebas/{pid}/ajuste", json={"ajuste": "  "})

    assert resp.status_code == 400


def test_ajuste_id_desconocido_responde_404(client):
    resp = client.put("/api/pruebas/9999/ajuste", json={"ajuste": "Cambio"})

    assert resp.status_code == 404


def test_resumen_cuenta_estados_y_ajustes(client, db_path):
    client.put(
        f"/api/pruebas/{id_de(db_path, 'PI-01')}/resultado",
        json={"resultado_obtenido": "OK", "estado": "APROBADA"},
    )
    client.put(
        f"/api/pruebas/{id_de(db_path, 'PI-02')}/resultado",
        json={"resultado_obtenido": "x", "estado": "DESVIACION", "observacion": "y"},
    )
    client.put(
        f"/api/pruebas/{id_de(db_path, 'PI-02')}/ajuste",
        json={"ajuste": "z"},
    )
    client.put(
        f"/api/pruebas/{id_de(db_path, 'PI-03')}/resultado",
        json={"resultado_obtenido": "x", "estado": "ERROR", "observacion": "y"},
    )

    resp = client.get("/api/pruebas/resumen")

    assert resp.status_code == 200
    assert resp.get_json() == {
        "total": 6,
        "aprobadas": 1,
        "desviaciones": 1,
        "errores": 1,
        "pendientes": 3,
        "con_ajuste": 1,
    }


def test_automaticas_registra_resultados_y_no_deja_lecturas(client, db_path):
    lecturas_antes = query(db_path, "SELECT COUNT(*) AS n FROM lectura")[0]["n"]
    alertas_antes = query(db_path, "SELECT COUNT(*) AS n FROM alerta")[0]["n"]

    resp = client.post("/api/pruebas/automaticas")

    assert resp.status_code == 200
    body = resp.get_json()
    assert body["total"] == 11
    assert body["aprobadas"] == 5
    codigos = [
        row["codigo"]
        for row in query(
            db_path,
            "SELECT codigo FROM prueba_funcionamiento WHERE codigo LIKE 'AUTO-%' ORDER BY codigo",
        )
    ]
    assert codigos == ["AUTO-01", "AUTO-02", "AUTO-03", "AUTO-04", "AUTO-05"]
    assert query(
        db_path,
        "SELECT estado FROM prueba_funcionamiento WHERE codigo LIKE 'AUTO-%'",
    ) == [{"estado": "APROBADA"}] * 5
    assert query(db_path, "SELECT COUNT(*) AS n FROM lectura")[0]["n"] == lecturas_antes
    assert query(db_path, "SELECT COUNT(*) AS n FROM alerta")[0]["n"] == alertas_antes
    assert query(db_path, "SELECT COUNT(*) AS n FROM error_insercion")[0]["n"] == 0


def test_automaticas_repetidas_actualizan_sin_duplicar(client, db_path):
    client.post("/api/pruebas/automaticas")
    client.post("/api/pruebas/automaticas")

    assert len(query(db_path, "SELECT id FROM prueba_funcionamiento WHERE codigo LIKE 'AUTO-%'")) == 5


def test_base_existente_sin_tabla_la_recibe_al_iniciar(db_path):
    create_app(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute("DROP TABLE prueba_funcionamiento")
    conn.commit()
    conn.close()

    client = create_app(db_path).test_client()

    assert client.get("/api/pruebas").status_code == 200
    assert client.get("/api/pruebas/resumen").get_json()["total"] == 0


def test_id_desbordado_en_rf13_responde_404(client):
    resp = client.put(
        "/api/pruebas/99999999999999999999999/resultado",
        json={"resultado_obtenido": "x", "estado": "APROBADA"},
    )
    assert resp.status_code == 404
    assert "error" in resp.get_json()

    resp = client.put(
        "/api/pruebas/99999999999999999999999/ajuste",
        json={"ajuste": "Cambio"},
    )
    assert resp.status_code == 404
    assert "error" in resp.get_json()
