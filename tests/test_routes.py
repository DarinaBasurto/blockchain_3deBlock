"""Pruebas de robustez de la API Flask."""

from __future__ import annotations

import json
import threading

import pytest

import app as appmod


def _tx(emisor="N0", receptor="N1", monto=10, **extra):
    datos = {"proposito": "moneda", "emisor": emisor, "receptor": receptor, "monto": monto}
    datos.update(extra)
    return datos


def _config(client, **overrides):
    datos = {"num_nodes": 10, "dificultad": 3, "modo": "pow", "semilla": "routes"}
    datos.update(overrides)
    return client.post("/config", json=datos)


def test_paginas_principales(client):
    for ruta in ("/", "/red", "/pos", "/cadena", "/zkp", "/bitacora"):
        respuesta = client.get(ruta)
        assert respuesta.status_code == 200, ruta


def test_app01_n_fuera_de_rango(client):
    for n in (9, 21, 0, -1):
        respuesta = _config(client, num_nodes=n)
        assert respuesta.status_code == 400, (n, respuesta.get_data(as_text=True))


def test_app02_json_malformado(client):
    respuesta = client.post(
        "/transaccion",
        data="{",
        content_type="application/json",
    )
    assert respuesta.status_code == 400
    assert respuesta.get_json()["ok"] is False


def test_app07_body_mayor_a_1mb(client):
    respuesta = client.post(
        "/transaccion",
        data="x" * (1024 * 1024 + 64),
        content_type="application/json",
    )
    assert respuesta.status_code == 413


def test_app08_modo_invalido(client):
    respuesta = _config(client, modo="otro")
    assert respuesta.status_code == 400


def test_app03_minar_dos_veces(client):
    assert _config(client, dificultad=5).status_code == 200
    primera = client.post("/minar", json={})
    segunda = client.post("/minar", json={})
    assert primera.status_code in (200, 202)
    assert segunda.status_code == 409, segunda.get_data(as_text=True)
    client.post("/reset", json={})


def test_app04_reset_y_config_en_caliente(client):
    assert _config(client, dificultad=5).status_code == 200
    assert client.post("/minar", json={}).status_code in (200, 202)
    assert client.post("/reset", json={}).status_code == 200
    assert _config(client, dificultad=3).status_code == 200


def test_app05_polling_a_mitad_de_ronda_pos(client):
    assert _config(client, modo="pos").status_code == 200
    ronda = client.post(
        "/pos_round",
        json={"apuestas": {"N0": 100, "N1": 100, "N2": 100}, "deshonesto": False},
    )
    assert ronda.status_code == 200, ronda.get_data(as_text=True)
    assert client.get("/estado").status_code == 200
    client.post("/reset", json={})


def test_app06_dos_pestanas_concurrentes(client):
    resultados: list[int] = []
    errores: list[BaseException] = []

    def consultar():
        try:
            resultados.append(appmod.app.test_client().get("/estado").status_code)
        except BaseException as exc:  # pragma: no cover - diagnóstico
            errores.append(exc)

    def enviar():
        try:
            resultados.append(
                appmod.app.test_client()
                .post("/transaccion", json=_tx(monto=5))
                .status_code
            )
        except BaseException as exc:  # pragma: no cover - diagnóstico
            errores.append(exc)

    hilos = [threading.Thread(target=consultar), threading.Thread(target=enviar)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join(timeout=10)

    assert not errores
    assert all(codigo != 500 for codigo in resultados)
    assert 200 in resultados


def test_tx_monto_cero_y_negativo(client):
    for monto in (0, -5):
        respuesta = client.post("/transaccion", json=_tx(monto=monto))
        assert respuesta.status_code in (400, 409), (monto, respuesta.get_data(as_text=True))
        assert respuesta.get_json()["ok"] is False


def test_tx_monto_no_finito(client):
    respuesta = client.post(
        "/transaccion",
        data=json.dumps({**_tx(), "monto": "nan"}),
        content_type="application/json",
    )
    assert respuesta.status_code == 400


def test_tx_emisor_igual_receptor(client):
    respuesta = client.post("/transaccion", json=_tx(receptor="N0"))
    assert respuesta.status_code in (400, 409)


def test_tx_firma_invalida(client):
    respuesta = client.post(
        "/transaccion",
        json=_tx(firma="00" * 64),
    )
    assert respuesta.status_code in (400, 409)


def test_tx_saldo_insuficiente(client):
    respuesta = client.post("/transaccion", json=_tx(monto=600))
    assert respuesta.status_code in (400, 409)
    assert respuesta.get_json()["ok"] is False


def test_tx_doble_gasto(client):
    primera = client.post("/transaccion", json=_tx(monto=300))
    segunda = client.post("/transaccion", json=_tx(monto=300))
    assert primera.status_code == 200, primera.get_data(as_text=True)
    assert segunda.status_code == 409, segunda.get_data(as_text=True)
    assert segunda.get_json()["codigo"] in {"DOBLE_GASTO", "DUPLICADO"}


def test_tx_declaracion_duplicada(client):
    base = {
        "proposito": "declaracion",
        "emisor": "N0",
        "tipo_declaracion": "inicial",
        "ejercicio": 2026,
        "contenido": "documento-a",
    }
    primera = client.post("/transaccion", json=base)
    segunda = client.post(
        "/transaccion",
        json={**base, "contenido": "documento-b"},
    )
    assert primera.status_code == 200, primera.get_data(as_text=True)
    assert segunda.status_code == 409, segunda.get_data(as_text=True)
    assert segunda.get_json()["codigo"] == "DECLARACION_DUPLICADA"


def test_zkp_prove_no_expone_secreto(client):
    secreto = "987654321"
    respuesta = client.post(
        "/zkp/prove",
        json={"secreto": secreto, "mensaje": "hola", "emisor": "N0"},
    )
    assert respuesta.status_code == 200, respuesta.get_data(as_text=True)
    cuerpo = respuesta.get_data(as_text=True)
    assert secreto not in cuerpo
    assert respuesta.get_json()["prueba"]["Y"]


def test_declaracion_no_expone_contenido(client):
    respuesta = client.post(
        "/transaccion",
        json={
            "proposito": "declaracion",
            "emisor": "N0",
            "tipo_declaracion": "inicial",
            "ejercicio": 2027,
            "contenido": "documento-secreto-que-no-debe-subir",
        },
    )
    assert respuesta.status_code == 200, respuesta.get_data(as_text=True)
    datos = respuesta.get_json()["tx"]["datos"]
    assert "contenido" not in datos
    assert "hash_declaracion" in datos
    estado = client.get("/estado").get_data(as_text=True)
    assert "documento-secreto-que-no-debe-subir" not in estado


def test_cabeceras_de_seguridad(client):
    respuesta = client.get("/")
    assert respuesta.headers["X-Content-Type-Options"] == "nosniff"
    assert respuesta.headers["X-Frame-Options"] == "DENY"
    assert "Content-Security-Policy" in respuesta.headers


def test_apuesta_pos_bloquea_saldo(client):
    assert _config(client, modo="pos").status_code == 200
    ronda = client.post(
        "/pos_round",
        json={"apuestas": {"N0": 400, "N1": 100}, "deshonesto": False},
    )
    assert ronda.status_code == 200, ronda.get_data(as_text=True)
    respuesta = client.post("/transaccion", json=_tx(monto=200))
    assert respuesta.status_code in (400, 409)
    assert respuesta.get_json()["ok"] is False


def test_zkp_verify_prueba_manipulada(client):
    prueba = client.post(
        "/zkp/prove",
        json={"secreto": "123", "mensaje": "hola", "emisor": "N0"},
    ).get_json()["prueba"]
    original = prueba["s"]
    prueba["s"] = ("0" if original[0] != "0" else "1") + original[1:]
    respuesta = client.post("/zkp/verify", json={"prueba": prueba, "emisor": "N0"})
    assert respuesta.status_code == 400
    assert respuesta.get_json()["ok"] is False
    assert respuesta.get_json()["codigo"] == "ZKP_INVALIDA"


@pytest.mark.parametrize("ruta", ["/minar", "/reset", "/pos_finalize"])
def test_rutas_mutables_exigen_json(client, ruta):
    respuesta = client.post(ruta, data="", content_type="text/plain")
    assert respuesta.status_code == 415, (ruta, respuesta.get_data(as_text=True))
    assert respuesta.get_json()["codigo"] == "CONTENT_TYPE"


@pytest.mark.parametrize("campo", ["num_nodes", "dificultad", "modo"])
def test_config_exige_campos(client, campo):
    datos = {"num_nodes": 10, "dificultad": 3, "modo": "pow", "semilla": "routes"}
    datos.pop(campo)
    respuesta = client.post("/config", json=datos)
    assert respuesta.status_code == 400, (campo, respuesta.get_data(as_text=True))
    assert campo in respuesta.get_json()["mensaje"]


def test_declaracion_hash_distinto(client):
    respuesta = client.post(
        "/transaccion",
        json={
            "proposito": "declaracion",
            "emisor": "N0",
            "tipo_declaracion": "inicial",
            "ejercicio": 2028,
            "contenido": "documento-hash-distinto",
            "hash_declaracion": "00" * 32,
        },
    )
    assert respuesta.status_code == 400, respuesta.get_data(as_text=True)
    assert respuesta.get_json()["codigo"] == "HASH_DECLARACION"


def test_error_zkp_es_html(client):
    respuesta = client.get("/zkp/no-existe")
    assert respuesta.status_code == 404
    assert respuesta.mimetype == "text/html"
