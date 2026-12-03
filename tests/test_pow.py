"""Pruebas de PoW, recompensas y madurez."""

from __future__ import annotations

import threading

from nucleo.bloque import (
    Bloque,
    CabeceraBloque,
    crear_genesis,
    validar_cadena_detalle,
)
from nucleo.cripto import Wallet
from nucleo.pow import RondaMinado, compute_balances
from nucleo.red import Nodo


def _nodos(cantidad: int = 3) -> list[Nodo]:
    return [Nodo(f"N{i}", Wallet.generar()) for i in range(cantidad)]


def test_nonces_disjuntos_y_timeout() -> None:
    nodos = _nodos(3)
    ronda = RondaMinado(
        nodos,
        [],
        crear_genesis().cabecera.hash,
        1,
        dificultad=64,
        timeout=5,
        max_intentos=3,
        timestamp=1234.0,
    )
    resultado = ronda.ejecutar()
    assert resultado["ganador"] is None
    assert ronda.stop_event.is_set()
    for i, nodo in enumerate(nodos):
        assert ronda.nonces_probados[nodo.id] == [i, i + 3, i + 6]
    assert not any(
        hilo.name.startswith("pow-") for hilo in threading.enumerate()
    )


def test_desempate_por_hash_menor() -> None:
    candidatos = {
        "N0": {"nodo_id": "N0", "hash": "ff" * 32},
        "N1": {"nodo_id": "N1", "hash": "00" * 32},
    }
    ganador = RondaMinado.pick_winner(candidatos)
    assert ganador is not None
    assert ganador["nodo_id"] == "N1"


def test_recompensa_explicita_no_falsificable() -> None:
    wallet = Wallet.generar()
    genesis = crear_genesis()
    cabecera = CabeceraBloque(
        altura=1,
        hash_anterior=genesis.cabecera.hash,
        dificultad=0,
        minero=wallet.direccion,
        recompensa=100.0,
        timestamp=1000.0,
    )
    bloque = Bloque(cabecera, [])
    ok, motivo = validar_cadena_detalle([genesis, bloque])
    assert not ok
    assert "Recompensa" in (motivo or "")


def test_madurez_seis_confirmaciones() -> None:
    wallet = Wallet.generar()
    cadena = [crear_genesis()]
    for altura in range(1, 8):
        cabecera = CabeceraBloque(
            altura=altura,
            hash_anterior=cadena[-1].cabecera.hash,
            dificultad=0,
            minero=wallet.direccion,
            recompensa=50.0,
            timestamp=1000.0 + altura,
        )
        cadena.append(Bloque(cabecera, []))

    balances = compute_balances(cadena, madurez=6)
    cuenta = balances[wallet.direccion]
    assert cuenta["disponible"] == 50.0
    assert cuenta["pendiente"] == 300.0


def test_dificultad_inalcanzable_no_cuelga() -> None:
    nodos = _nodos(2)
    ronda = RondaMinado(
        nodos,
        [],
        crear_genesis().cabecera.hash,
        1,
        dificultad=64,
        timeout=0.1,
        max_intentos=10**9,
        timestamp=1234.0,
    )
    resultado = ronda.ejecutar()
    assert resultado["ganador"] is None
    assert resultado["error"] == "timeout"
