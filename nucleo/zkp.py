"""Prueba de conocimiento cero Schnorr (Fiat–Shamir) sobre secp256k1.

Demuestra conocimiento de un escalar `x` tal que `Y = xG`, sin revelar `x`.
La prueba se liga a un `message_hash` y al emisor para evitar replay entre
cuentas. Es material educativo: no es constante en tiempo ni apta para
producción sin una auditoría criptográfica.
"""

from __future__ import annotations

import secrets
from typing import Any

from py_ecc.secp256k1 import G, N, secp256k1

from .cripto import canonical_json, es_hex, sha256_hex

DOMINIO = "3deBlock-zkp-v1"
P = secp256k1.P


class ErrorZKP(ValueError):
    """Prueba ZKP inválida o mal formada."""


def _punto_valido(punto: Any) -> bool:
    if not isinstance(punto, tuple) or len(punto) != 2:
        return False
    x, y = punto
    if not isinstance(x, int) or not isinstance(y, int):
        return False
    if not (0 <= x < P and 0 <= y < P):
        return False
    return (y * y - (x * x * x + 7)) % P == 0


def serializar_punto(punto: tuple[int, int]) -> str:
    if not _punto_valido(punto):
        raise ErrorZKP("Punto fuera de la curva")
    x, y = punto
    return f"{x:064x}{y:064x}"


def deserializar_punto(valor: Any, nombre: str = "punto") -> tuple[int, int]:
    if not es_hex(valor, 128):
        raise ErrorZKP(f"{nombre} debe ser 128 hex")
    x = int(valor[:64], 16)
    y = int(valor[64:], 16)
    punto = (x, y)
    if not _punto_valido(punto):
        raise ErrorZKP(f"{nombre} fuera de la curva")
    return punto


def serializar_escalar(valor: int) -> str:
    if not isinstance(valor, int) or not 1 <= valor < N:
        raise ErrorZKP("Escalar fuera de rango")
    return f"{valor:064x}"


def parsear_escalar(valor: Any, nombre: str = "escalar") -> int:
    if isinstance(valor, bool):
        raise ErrorZKP(f"{nombre} inválido")
    if isinstance(valor, int):
        numero = valor
    elif isinstance(valor, str):
        texto = valor.strip().lower()
        if len(texto) > 80:
            raise ErrorZKP(f"{nombre} inválido")
        try:
            if texto.startswith("0x"):
                numero = int(texto, 16)
            elif texto.isdigit():
                numero = int(texto, 10)
            else:
                numero = int(texto, 16)
        except ValueError as exc:
            raise ErrorZKP(f"{nombre} inválido") from exc
    else:
        raise ErrorZKP(f"{nombre} inválido")
    if not 1 <= numero < N:
        raise ErrorZKP(f"{nombre} fuera de rango")
    return numero


def hash_a_escalar(
    Y: tuple[int, int],
    R: tuple[int, int],
    message_hash: str,
    emisor: str,
) -> int:
    if not es_hex(message_hash, 64):
        raise ErrorZKP("message_hash inválido")
    if not isinstance(emisor, str) or not emisor:
        raise ErrorZKP("emisor inválido")
    payload = [
        DOMINIO,
        serializar_punto(G),
        serializar_punto(Y),
        serializar_punto(R),
        message_hash,
        emisor,
    ]
    digest = int(sha256_hex(canonical_json(payload)), 16)
    return (digest % N) or 1


def hash_mensaje(mensaje: Any) -> str:
    return sha256_hex(canonical_json(mensaje))


def generar_prueba(
    secreto: Any,
    message_hash: str,
    emisor: str,
) -> dict[str, str]:
    """Genera una prueba sin devolver jamás el secreto."""
    x = parsear_escalar(secreto, "secreto")
    if not es_hex(message_hash, 64):
        raise ErrorZKP("message_hash inválido")
    if not isinstance(emisor, str) or not emisor:
        raise ErrorZKP("emisor inválido")

    Y = secp256k1.multiply(G, x)
    if Y is None:
        raise ErrorZKP("Punto público inválido")

    while True:
        r = secrets.randbelow(N - 1) + 1
        R = secp256k1.multiply(G, r)
        if R is not None:
            break
    c = hash_a_escalar(Y, R, message_hash, emisor)
    s = (r + c * x) % N
    if s == 0:
        return generar_prueba(secreto, message_hash, emisor)
    return {
        "Y": serializar_punto(Y),
        "R": serializar_punto(R),
        "s": serializar_escalar(s),
        "message_hash": message_hash,
    }


def verificar_prueba(
    prueba: dict[str, Any],
    emisor: str,
    message_hash: str | None = None,
) -> tuple[bool, str | None]:
    try:
        if not isinstance(prueba, dict):
            raise ErrorZKP("prueba inválida")
        Y = deserializar_punto(prueba.get("Y"), "Y")
        R = deserializar_punto(prueba.get("R"), "R")
        s = parsear_escalar(prueba.get("s"), "s")
        hash_prueba = prueba.get("message_hash")
        if not es_hex(hash_prueba, 64):
            raise ErrorZKP("message_hash inválido")
        if message_hash is not None and hash_prueba != message_hash:
            raise ErrorZKP("message_hash no coincide")
        if not isinstance(emisor, str) or not emisor:
            raise ErrorZKP("emisor inválido")

        c = hash_a_escalar(Y, R, hash_prueba, emisor)
        izquierda = secp256k1.multiply(G, s)
        cY = secp256k1.multiply(Y, c)
        derecha = secp256k1.add(R, cY)
        if izquierda is None or derecha is None:
            raise ErrorZKP("Punto infinito")
        if izquierda != derecha:
            raise ErrorZKP("La prueba no verifica")
        return True, None
    except (ErrorZKP, TypeError, ValueError, KeyError) as exc:
        return False, str(exc)


def verificar(
    prueba: dict[str, Any],
    emisor: str,
    message_hash: str | None = None,
) -> bool:
    ok, _ = verificar_prueba(prueba, emisor, message_hash)
    return ok


def zkp_de_declaracion(datos: dict[str, Any], emisor: str) -> tuple[bool, str | None]:
    """Valida la prueba opcional incrustada en `datos`."""
    prueba = datos.get("zkp")
    if prueba is None:
        return True, None
    return verificar_prueba(prueba, emisor, datos.get("hash_declaracion"))
