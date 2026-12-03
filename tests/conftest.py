"""Fixtures compartidas de la suite."""

from __future__ import annotations

import pytest

from nucleo.bloque import REGISTRO, Transaccion
from nucleo.cripto import Wallet, hash_declaracion, sha256_hex


@pytest.fixture
def wallet_a() -> Wallet:
    return Wallet.generar()


@pytest.fixture
def wallet_b() -> Wallet:
    return Wallet.generar()


@pytest.fixture
def tx_factory(wallet_a: Wallet, wallet_b: Wallet):
    def crear(
        monto: float = 10.0,
        *,
        emisor: Wallet | None = None,
        receptor: str | None = None,
        proposito: str = "moneda",
        datos: dict | None = None,
        firmar: bool = True,
    ) -> Transaccion:
        emisor = emisor or wallet_a
        tx = Transaccion(
            emisor.direccion,
            receptor or wallet_b.direccion,
            monto,
            proposito=proposito,
            datos=datos or {},
        )
        if firmar:
            tx.firmar(emisor)
        return tx

    return crear


@pytest.fixture
def declaracion_factory(wallet_a: Wallet):
    def crear(ejercicio: int = 2026, *, emisor: Wallet | None = None) -> Transaccion:
        emisor = emisor or wallet_a
        contenido = {"documento": "declaracion-demo.pdf", "paginas": 3}
        datos = {
            "tipo_declaracion": "inicial",
            "ejercicio": ejercicio,
            "contenido": contenido,
            "hash_declaracion": hash_declaracion(contenido),
            "zkp": {
                "Y": "00" * 64,
                "R": "00" * 64,
                "s": "01",
                "message_hash": sha256_hex("demo"),
            },
        }
        tx = Transaccion(emisor.direccion, REGISTRO, 0.0, proposito="declaracion", datos=datos)
        tx.firmar(emisor)
        return tx

    return crear


@pytest.fixture
def client():
    import app as appmod

    appmod.app.config.update(TESTING=True)
    with appmod.app.test_client() as cliente:
        cliente.post("/reset", json={})
        respuesta = cliente.post(
            "/config",
            json={
                "num_nodes": 10,
                "dificultad": 3,
                "modo": "pow",
                "semilla": "pytest-2026",
            },
        )
        assert respuesta.status_code == 200, respuesta.get_data(as_text=True)
        yield cliente
        cliente.post("/reset", json={})
