"""Casos CRIPTO y KEY del plan."""

from __future__ import annotations

from pathlib import Path

from nucleo.cripto import (
    Wallet,
    canonical_json,
    sha256_hex,
    verificar_firma,
    wallet_desde_passphrase,
)


def test_canonical_json_es_determinista():
    a = {"z": 1, "a": {"d": 4, "c": 3}, "m": [1, 2]}
    b = {"m": [1, 2], "a": {"c": 3, "d": 4}, "z": 1}
    assert canonical_json(a) == canonical_json(b)
    assert canonical_json(a) != canonical_json({"z": 1, "a": {"d": 4, "c": 3}, "m": [2, 1]})


def test_firma_ed25519_valida():
    wallet = Wallet.generar()
    payload = sha256_hex("declaracion")
    firma = wallet.firmar(payload)
    assert verificar_firma(wallet.direccion, payload, firma)


def test_firma_manipulada_es_rechazada():
    wallet = Wallet.generar()
    payload = sha256_hex("declaracion")
    firma = wallet.firmar(payload)
    alterada = firma[:-1] + ("0" if firma[-1] != "0" else "1")
    assert not verificar_firma(wallet.direccion, payload, alterada)
    assert not verificar_firma(wallet.direccion, sha256_hex("otra"), firma)


def test_pbkdf2_es_determinista_por_nodo():
    a1 = wallet_desde_passphrase("frase-demo", "N0")
    a2 = wallet_desde_passphrase("frase-demo", "N0")
    b = wallet_desde_passphrase("frase-demo", "N1")
    c = wallet_desde_passphrase("otra-frase", "N0")
    assert a1.direccion == a2.direccion
    assert a1.direccion != b.direccion
    assert a1.direccion != c.direccion


def test_wallet_no_expone_clave_privada():
    wallet = Wallet.generar()
    serializada = wallet.to_dict()
    assert "privada" not in serializada
    assert "private" not in serializada
    assert set(serializada) == {"direccion", "publica"}


def test_no_hay_claves_privadas_en_texto_plano():
    raiz = Path(__file__).resolve().parents[1] / "nucleo"
    for archivo in raiz.glob("*.py"):
        texto = archivo.read_text(encoding="utf-8").lower()
        assert "begin private key" not in texto
        assert "private_key = \"" not in texto
