"""Pruebas de red, saldos y doble gasto."""

from __future__ import annotations

import time

import pytest

from nucleo.bloque import (
    Bloque,
    CabeceraBloque,
    REGISTRO,
    Transaccion,
    crear_genesis,
)
from nucleo.cripto import hash_declaracion
from nucleo.red import ErrorSimulacion, Nodo, Simulacion


def _declaracion(wallet, ejercicio=2026, contenido="documento-a"):
    datos = {
        "tipo_declaracion": "inicial",
        "ejercicio": ejercicio,
        "contenido": contenido,
        "hash_declaracion": hash_declaracion({"contenido": contenido}),
    }
    tx = Transaccion(
        wallet.direccion,
        REGISTRO,
        0.0,
        proposito="declaracion",
        datos=datos,
    )
    tx.firmar(wallet)
    return tx


def test_saldo_insuficiente():
    sim = Simulacion(num_nodes=10, dificultad=3, semilla="red-1")
    wallet = sim.wallet_de("N0")
    assert wallet is not None
    tx = Transaccion(wallet.direccion, sim.wallet_de("N1").direccion, 600.0)
    tx.firmar(wallet)

    ok, codigo, _ = sim.agregar_transaccion(tx)
    assert ok is False
    assert codigo == "SALDO_INSUFICIENTE"


def test_doble_gasto_en_mempool():
    sim = Simulacion(num_nodes=10, dificultad=3, semilla="red-2")
    wallet = sim.wallet_de("N0")
    receptor = sim.wallet_de("N1").direccion
    primera = Transaccion(wallet.direccion, receptor, 300.0)
    primera.firmar(wallet)
    segunda = Transaccion(wallet.direccion, receptor, 300.0, timestamp=time.time() + 1)
    segunda.firmar(wallet)

    assert sim.agregar_transaccion(primera)[0] is True
    ok, codigo, _ = sim.agregar_transaccion(segunda)
    assert ok is False
    assert codigo == "DOBLE_GASTO"


def test_declaracion_inicial_duplicada():
    sim = Simulacion(num_nodes=10, dificultad=3, semilla="red-3")
    wallet = sim.wallet_de("N0")
    primera = _declaracion(wallet, contenido="documento-a")
    segunda = _declaracion(wallet, contenido="documento-b")

    assert sim.agregar_transaccion(primera)[0] is True
    ok, codigo, _ = sim.agregar_transaccion(segunda)
    assert ok is False
    assert codigo == "DECLARACION_DUPLICADA"


def test_cadena_mas_corta_no_reemplaza():
    wallet = crear_genesis()  # noqa: F841 - solo para tipado/import claro
    nodo = Nodo("N0", Simulacion(num_nodes=10, dificultad=3).wallet_de("N0"))
    genesis = nodo.cadena[0]

    def bloque(prev, altura):
        cabecera = CabeceraBloque(
            altura=altura,
            hash_anterior=prev.cabecera.hash,
            dificultad=0,
            minero=nodo.direccion,
            recompensa=50.0,
            timestamp=time.time() + altura,
        )
        return Bloque(cabecera, [])

    b1 = bloque(genesis, 1)
    b2 = bloque(b1, 2)
    ok, motivo = nodo.recibir_cadena([genesis, b1, b2], dificultad=0)
    assert ok is True, motivo
    assert len(nodo.cadena) == 3

    ok, motivo = nodo.recibir_cadena([genesis, b1], dificultad=0)
    assert ok is False
    assert "más larga" in (motivo or "")
    assert len(nodo.cadena) == 3


def test_apuesta_mayor_al_saldo():
    sim = Simulacion(num_nodes=10, dificultad=3, modo="pos", semilla="red-4")
    with pytest.raises(ErrorSimulacion):
        sim.iniciar_pos({"N0": 600.0})
