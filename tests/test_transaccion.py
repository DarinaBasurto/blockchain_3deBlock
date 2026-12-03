"""Casos TX del plan: validación de transacciones."""

from __future__ import annotations

import math

import pytest

from nucleo.bloque import ErrorBloque, REGISTRO, Transaccion


def test_monto_monetario_cero_o_negativo(tx_factory):
    for monto in (0, -1, -0.01):
        tx = tx_factory(monto=monto)
        with pytest.raises(ErrorBloque):
            tx.validar()


def test_monto_no_numerico_o_no_finito(tx_factory):
    from nucleo.cripto import ErrorCripto

    for monto in ("abc", float("nan"), float("inf"), float("-inf")):
        with pytest.raises((ErrorBloque, ErrorCripto)):
            tx = tx_factory(monto=monto)
            tx.validar()


def test_emisor_igual_a_receptor(tx_factory, wallet_a):
    tx = tx_factory(receptor=wallet_a.direccion)
    with pytest.raises(ErrorBloque):
        tx.validar()


def test_firma_invalida(tx_factory):
    tx = tx_factory()
    tx.firma = "00" * 64
    with pytest.raises(ErrorBloque):
        tx.validar()


def test_tx_id_manipulado(tx_factory):
    tx = tx_factory()
    tx.tx_id = "00" * 32
    with pytest.raises(ErrorBloque):
        tx.validar()


def test_declaracion_valida_con_monto_cero(declaracion_factory):
    tx = declaracion_factory()
    assert tx.proposito == "declaracion"
    assert tx.receptor == REGISTRO
    assert tx.validar() is True


def test_declaracion_con_monto_distinto_de_cero(declaracion_factory):
    tx = declaracion_factory()
    tx.monto = 1.0
    with pytest.raises(ErrorBloque):
        tx.validar()


def test_timestamp_invalido(tx_factory):
    tx = tx_factory()
    tx.timestamp = math.nan
    with pytest.raises(ErrorBloque):
        tx.validar()


def test_datos_demasiado_grandes(tx_factory):
    tx = tx_factory(datos={"relleno": "x" * 9000})
    with pytest.raises(ErrorBloque):
        tx.validar()
