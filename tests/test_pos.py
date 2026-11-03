"""Pruebas de PoS: apuestas, sorteo, 2/3, certificado y slashing."""

from __future__ import annotations

import pytest

from nucleo.cripto import Wallet
from nucleo.pos import (
    ErrorPoS,
    ProofOfStake,
    RondaPoS,
    Validator,
)
from nucleo.red import ErrorSimulacion, Simulacion


def _validadores(stakes: tuple[float, ...] = (100.0, 100.0, 100.0)) -> list[Validator]:
    validadores: list[Validator] = []
    for indice, stake in enumerate(stakes):
        wallet = Wallet.generar()
        validadores.append(
            Validator(f"V{indice}", wallet.direccion, wallet, stake=stake)
        )
    return validadores


def _ronda(
    validadores: list[Validator] | None = None,
    *,
    deshonesto: bool = False,
) -> RondaPoS:
    return RondaPoS(
        validadores or _validadores(),
        semilla="semilla-reproducible",
        numero_bloque=1,
        deshonesto=deshonesto,
    )


def _apostar_todo(ronda: RondaPoS) -> None:
    ronda.apostar({v.id: v.stake for v in ronda.validadores.values()})


def test_apuesta_mayor_que_saldo_y_apuestas_invalidas() -> None:
    sim = Simulacion(num_nodes=10, modo="pos", dificultad=3)
    with pytest.raises(ErrorSimulacion):
        sim.iniciar_pos({"N0": 600.0})
    with pytest.raises(ErrorSimulacion):
        sim.iniciar_pos({"N0": 0.0})
    with pytest.raises(ErrorSimulacion):
        sim.iniciar_pos({"N0": -1.0})
    with pytest.raises(ErrorSimulacion):
        sim.iniciar_pos({"N9": 100.0})


def test_sorteo_reproducible() -> None:
    primera = _ronda()
    segunda = _ronda()
    _apostar_todo(primera)
    _apostar_todo(segunda)
    assert primera.sortear().id == segunda.sortear().id


def test_umbral_dos_tercios_exacto() -> None:
    aceptada = _ronda(_validadores((100.0, 100.0, 100.0)))
    _apostar_todo(aceptada)
    aceptada.sortear()
    aceptada.votar("V0", "si")
    aceptada.votar("V1", "si")
    resultado = aceptada.finalizar()
    assert resultado["V"] == 200.0
    assert resultado["A"] == 300.0
    assert resultado["valida"] is True

    rechazada = _ronda(_validadores((100.0, 99.0, 101.0)))
    rechazada.apostar({"V0": 100.0, "V1": 99.0, "V2": 101.0})
    rechazada.sortear()
    rechazada.votar("V0", "si")
    rechazada.votar("V1", "si")
    resultado = rechazada.finalizar()
    assert resultado["V"] == 199.0
    assert resultado["A"] == 300.0
    assert resultado["valida"] is False


def test_voto_duplicado_y_desconocido() -> None:
    ronda = _ronda()
    _apostar_todo(ronda)
    ronda.sortear()
    ronda.votar("V0", "si")
    with pytest.raises(ErrorPoS):
        ronda.votar("V0", "no")
    with pytest.raises(ErrorPoS):
        ronda.votar("V9", "si")


def test_proponente_deshonesto_pierde_apuesta() -> None:
    ronda = _ronda(deshonesto=True)
    _apostar_todo(ronda)
    proponente = ronda.sortear()
    stake_original = proponente.stake
    ronda.votar_todos("si")
    resultado = ronda.finalizar()
    assert resultado["valida"] is True
    assert proponente.id in resultado["castigados"]
    assert proponente.stake == 0.0
    assert stake_original == 100.0


def test_todos_castigados_suspende() -> None:
    validadores = _validadores((100.0,))
    ronda = _ronda(validadores, deshonesto=True)
    _apostar_todo(ronda)
    ronda.sortear()
    ronda.votar_todos("si")
    ronda.finalizar()
    assert validadores[0].activo is False

    with pytest.raises(ErrorPoS):
        ronda.apostar({"V0": 100.0})

    with pytest.raises(ErrorPoS):
        RondaPoS([]).apostar({})


def test_certificado_valido_e_invalido() -> None:
    ronda = _ronda()
    _apostar_todo(ronda)
    ronda.sortear()
    ronda.votar_todos("si")
    resultado = ronda.finalizar()
    assert resultado["valida"] is True
    bloque = resultado["bloque"]
    validadores = {v.id: v.direccion for v in ronda.validadores.values()}
    ok, motivo = ProofOfStake().validar_bloque(bloque, None, validadores)
    assert ok, motivo

    bloque.cabecera.pos_proof["V"] = 0.0
    ok, _ = ProofOfStake().validar_bloque(bloque, None, validadores)
    assert not ok


def test_finalizar_pos_en_simulacion() -> None:
    sim = Simulacion(num_nodes=10, modo="pos", dificultad=3, semilla="pos-test")
    estado = sim.iniciar_pos({"N0": 100.0, "N1": 100.0, "N2": 100.0})
    assert estado["estado"] == "VOTACION"
    sim.votar_pos("todos", "si")
    resultado = sim.finalizar_pos()
    assert resultado["estado"] == "ACEPTADO"
    assert resultado["bloque"] is not None
    assert sim.nodos[0].altura == 1
