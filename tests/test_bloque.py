"""Casos BLK y recompensa explícita."""

from __future__ import annotations

import copy
import time

from nucleo.bloque import (
    Bloque,
    CabeceraBloque,
    RECOMPENSA_POR_DEFECTO,
    crear_genesis,
    validar_cadena,
    validar_cadena_detalle,
)


def _bloque(altura, previo, minero, recompensa=RECOMPENSA_POR_DEFECTO, txs=None):
    cabecera = CabeceraBloque(
        altura=altura,
        hash_anterior=previo.cabecera.hash,
        timestamp=time.time(),
        dificultad=0,
        minero=minero,
        recompensa=recompensa,
        consenso="pow",
    )
    return Bloque(cabecera, txs or [])


def test_genesis_valido():
    genesis = crear_genesis()
    ok, motivo = validar_cadena_detalle([genesis])
    assert ok, motivo


def test_cadena_con_bloque_y_transaccion_valida(tx_factory, wallet_a):
    genesis = crear_genesis()
    tx = tx_factory()
    bloque = _bloque(1, genesis, wallet_a.direccion, txs=[tx])
    ok, motivo = validar_cadena_detalle([genesis, bloque])
    assert ok, motivo


def test_hash_de_bloque_alterado(tx_factory, wallet_a):
    genesis = crear_genesis()
    bloque = _bloque(1, genesis, wallet_a.direccion, txs=[tx_factory()])
    alterado = copy.deepcopy(bloque)
    alterado.cabecera.hash = "00" * 32
    assert not validar_cadena([genesis, alterado])


def test_hash_anterior_incorrecto(tx_factory, wallet_a):
    genesis = crear_genesis()
    bloque = _bloque(1, genesis, wallet_a.direccion, txs=[tx_factory()])
    bloque.cabecera.hash_anterior = "11" * 32
    bloque.recalcular_hash()
    assert not validar_cadena([genesis, bloque])


def test_merkle_root_incorrecto(tx_factory, wallet_a):
    genesis = crear_genesis()
    bloque = _bloque(1, genesis, wallet_a.direccion, txs=[tx_factory()])
    bloque.cabecera.merkle_root = "22" * 32
    bloque.cabecera.hash = bloque.cabecera.calcular_hash()
    assert not validar_cadena([genesis, bloque])


def test_recompensa_distinta_de_cincuenta_es_invalida(wallet_a):
    genesis = crear_genesis()
    bloque = _bloque(1, genesis, wallet_a.direccion, recompensa=100)
    assert not validar_cadena([genesis, bloque])


def test_recompensa_exacta_es_valida(wallet_a):
    genesis = crear_genesis()
    bloque = _bloque(1, genesis, wallet_a.direccion)
    assert validar_cadena([genesis, bloque])
