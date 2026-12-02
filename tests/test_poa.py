"""Pruebas de la prueba de autoridad con tres instituciones."""

from __future__ import annotations

import copy

import pytest

from nucleo.bloque import validar_cadena_detalle
from nucleo.poa import (
    ProofOfAuthority,
    autoridades_de,
    proposer_de,
)
from nucleo.red import Simulacion


def _sim_poa() -> Simulacion:
    return Simulacion(num_nodes=10, dificultad=3, modo="poa", semilla="poa-test")


def test_autoridades_y_turno() -> None:
    autoridades = autoridades_de({f"N{i}": f"dir-{i}" for i in range(10)})
    assert autoridades == ["N0", "N1", "N2"]
    assert proposer_de(1, autoridades) == "N0"
    assert proposer_de(2, autoridades) == "N1"
    assert proposer_de(3, autoridades) == "N2"
    assert proposer_de(4, autoridades) == "N0"


def test_bloques_poa_validos_y_cadena() -> None:
    sim = _sim_poa()
    for esperado in ("N0", "N1", "N2"):
        resultado = sim.proponer_bloque_poa()
        assert resultado["poa"]["estado"] == "ACEPTADO"
        assert resultado["poa"]["proponente"] == esperado
    snapshot = sim.snapshot()
    assert snapshot["altura"] == 3
    assert snapshot["cadena_valida"] is True
    assert snapshot["poa"]["autoridades"] == ["N0", "N1", "N2"]


def test_poa_rechaza_firma_alterada() -> None:
    sim = _sim_poa()
    sim.proponer_bloque_poa()
    bloque = copy.deepcopy(sim.nodos[0].cadena[-1])
    bloque.cabecera.poa_proof["firma"] = "00" * 64
    ok, motivo = ProofOfAuthority(sim.autoridades).validar_bloque(
        bloque, sim.nodos[0].cadena[-2], sim._validadores_map()
    )
    assert ok is False
    assert "firma" in (motivo or "").lower()


def test_poa_rechaza_autoridad_desconocida() -> None:
    sim = _sim_poa()
    sim.proponer_bloque_poa()
    bloque = copy.deepcopy(sim.nodos[0].cadena[-1])
    bloque.cabecera.poa_proof["proposer"] = "N9"
    ok, motivo = ProofOfAuthority(sim.autoridades).validar_bloque(
        bloque, sim.nodos[0].cadena[-2], sim._validadores_map()
    )
    assert ok is False
    assert "autorizado" in (motivo or "").lower()


def test_poa_rechaza_altura_manipulada() -> None:
    sim = _sim_poa()
    sim.proponer_bloque_poa()
    bloque = copy.deepcopy(sim.nodos[0].cadena[-1])
    bloque.cabecera.poa_proof["altura"] = 99
    ok, motivo = ProofOfAuthority(sim.autoridades).validar_bloque(
        bloque, sim.nodos[0].cadena[-2], sim._validadores_map()
    )
    assert ok is False
    assert "altura" in (motivo or "").lower()


def test_cadena_poa_manipulada_es_invalida() -> None:
    sim = _sim_poa()
    sim.proponer_bloque_poa()
    sim.proponer_bloque_poa()
    cadena = copy.deepcopy(sim.nodos[0].cadena)
    cadena[-1].cabecera.poa_proof["firma"] = "00" * 64
    ok, motivo = validar_cadena_detalle(
        cadena,
        validadores=sim._validadores_map(),
        autoridades=sim.autoridades,
    )
    assert ok is False
    assert "firma" in (motivo or "").lower()


def test_config_poa_y_rechazo_de_otros_modos(client) -> None:
    datos = {
        "num_nodes": 10,
        "dificultad": 3,
        "modo": "poa",
        "semilla": "poa-rutas",
    }
    respuesta = client.post("/config", json=datos)
    assert respuesta.status_code == 200, respuesta.get_data(as_text=True)
    estado = client.get("/estado").get_json()
    assert estado["config"]["modo"] == "poa"
    assert estado["poa"]["autoridades"] == ["N0", "N1", "N2"]

    bloque = client.post("/poa_block", json={})
    assert bloque.status_code == 200, bloque.get_data(as_text=True)
    assert bloque.get_json()["poa"]["estado"] == "ACEPTADO"

    assert client.post("/minar", json={}).status_code == 409
    assert client.post("/pos_round", json={"apuestas": {"N0": 10}}).status_code == 409


def test_poa_exige_json(client) -> None:
    respuesta = client.post("/poa_block", data="", content_type="text/plain")
    assert respuesta.status_code == 415
    assert respuesta.get_json()["codigo"] == "CONTENT_TYPE"


@pytest.mark.parametrize("modo", ["pow", "pos"])
def test_modos_anteriores_conservan_su_flujo(client, modo) -> None:
    datos = {"num_nodes": 10, "dificultad": 3, "modo": modo, "semilla": "regresion"}
    assert client.post("/config", json=datos).status_code == 200
    if modo == "pow":
        assert client.post("/minar", json={}).status_code in (200, 202)
    else:
        ronda = client.post(
            "/pos_round",
            json={"apuestas": {"N0": 100, "N1": 100, "N2": 100}},
        )
        assert ronda.status_code == 200, ronda.get_data(as_text=True)
