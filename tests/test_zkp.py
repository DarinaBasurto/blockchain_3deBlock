"""Pruebas del punto extra: Schnorr no interactivo sobre secp256k1."""

from __future__ import annotations

import pytest

from nucleo.bloque import REGISTRO, Transaccion
from nucleo.cripto import Wallet, hash_declaracion
from nucleo.red import Simulacion
from nucleo.zkp import (
    ErrorZKP,
    generar_prueba,
    hash_mensaje,
    parsear_escalar,
    verificar,
    verificar_prueba,
)


def _prueba_valida() -> tuple[Wallet, str, dict]:
    wallet = Wallet.generar()
    mensaje = hash_mensaje({"documento": "declaracion-demo.pdf"})
    prueba = generar_prueba(12345, mensaje, wallet.direccion)
    return wallet, mensaje, prueba


def test_prueba_valida() -> None:
    wallet, mensaje, prueba = _prueba_valida()
    ok, motivo = verificar_prueba(prueba, wallet.direccion, mensaje)
    assert ok, motivo
    assert verificar(prueba, wallet.direccion)


def test_prueba_manipulada() -> None:
    wallet, _, prueba = _prueba_valida()
    prueba["s"] = "1" if prueba["s"] != "1" else "2"
    ok, _ = verificar_prueba(prueba, wallet.direccion)
    assert not ok


def test_mensaje_o_emisor_incorrectos() -> None:
    wallet, mensaje, prueba = _prueba_valida()
    ok, _ = verificar_prueba(prueba, wallet.direccion, hash_mensaje("otro"))
    assert not ok

    ok, _ = verificar_prueba(prueba, Wallet.generar().direccion, mensaje)
    assert not ok


def test_escalares_decimal_y_hex() -> None:
    assert parsear_escalar("123") == 123
    assert parsear_escalar("0x7b") == 123
    assert parsear_escalar("7b") == 123
    with pytest.raises(ErrorZKP):
        parsear_escalar("0")
    with pytest.raises(ErrorZKP):
        parsear_escalar("no-es-un-numero")


def test_secreto_no_se_expone() -> None:
    _, _, prueba = _prueba_valida()
    assert "12345" not in str(prueba)
    assert set(prueba) == {"Y", "R", "s", "message_hash"}


def test_tx_con_zkp_valida_y_manipulada() -> None:
    sim = Simulacion(num_nodes=10, dificultad=3)
    wallet = sim.wallet_de("N0")
    assert wallet is not None
    contenido = {"documento": "demo.pdf", "paginas": 2}
    datos = {
        "tipo_declaracion": "inicial",
        "ejercicio": 2026,
        "contenido": contenido,
        "hash_declaracion": hash_declaracion(contenido),
    }
    datos["zkp"] = generar_prueba(98765, datos["hash_declaracion"], wallet.direccion)
    tx = Transaccion(
        wallet.direccion,
        REGISTRO,
        0.0,
        proposito="declaracion",
        datos=datos,
    )
    tx.firmar(wallet)
    ok, codigo, motivo = sim.validar_transaccion(tx)
    assert ok, (codigo, motivo)

    tx.datos["zkp"]["s"] = "1"
    tx.tx_id = tx.calcular_id()
    tx.firmar(wallet)
    ok, codigo, _ = sim.validar_transaccion(tx)
    assert not ok
    assert codigo == "ZKP_INVALIDA"
