"""Primitivas criptográficas y utilidades de serialización.

Ed25519 se usa para firmar transacciones, votos PoS y bloques. Las claves
privadas de los nodos se derivan con PBKDF2 y nunca se serializan.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from dataclasses import dataclass
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

PBKDF2_ITERACIONES = 200_000
LONGITUD_CLAVE = 32


class ErrorCripto(ValueError):
    """Error controlado de criptografía o formato."""


def canonical_json(obj: Any) -> bytes:
    """Serialización JSON determinista usada por todos los hashes."""
    try:
        texto = json.dumps(
            obj,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ErrorCripto(f"Objeto no serializable: {exc}") from exc
    return texto.encode("utf-8")


def sha256_bytes(data: bytes | str | Any) -> bytes:
    if isinstance(data, bytes):
        crudo = data
    elif isinstance(data, str):
        crudo = data.encode("utf-8")
    else:
        crudo = canonical_json(data)
    return hashlib.sha256(crudo).digest()


def sha256_hex(data: bytes | str | Any) -> str:
    return sha256_bytes(data).hex()


def es_hex(valor: Any, longitud: int | None = None) -> bool:
    if not isinstance(valor, str):
        return False
    if longitud is not None and len(valor) != longitud:
        return False
    if len(valor) % 2 != 0:
        return False
    try:
        bytes.fromhex(valor)
    except ValueError:
        return False
    return True


def normalizar_hex(valor: str, longitud: int | None = None) -> str:
    if not isinstance(valor, str):
        raise ErrorCripto("Se esperaba una cadena hexadecimal")
    valor = valor.strip().lower()
    if valor.startswith("0x"):
        valor = valor[2:]
    if not es_hex(valor, longitud):
        raise ErrorCripto("Hexadecimal inválido")
    return valor


@dataclass(frozen=True)
class Wallet:
    """Par Ed25519. La clave privada no se expone en `to_dict`."""

    private_key: Ed25519PrivateKey

    @property
    def public_key(self) -> bytes:
        return self.private_key.public_key().public_bytes_raw()

    @property
    def direccion(self) -> str:
        return self.public_key.hex()

    def firmar(self, payload: bytes | str | Any) -> str:
        if isinstance(payload, bytes):
            datos = payload
        elif isinstance(payload, str):
            datos = payload.encode("utf-8")
        else:
            datos = canonical_json(payload)
        return self.private_key.sign(datos).hex()

    def to_dict(self) -> dict[str, str]:
        return {"direccion": self.direccion, "publica": self.public_key.hex()}

    @classmethod
    def generar(cls) -> "Wallet":
        return cls(Ed25519PrivateKey.generate())

    @classmethod
    def desde_seed(cls, seed: bytes) -> "Wallet":
        if len(seed) != 32:
            raise ErrorCripto("La semilla Ed25519 debe tener 32 bytes")
        return cls(Ed25519PrivateKey.from_private_bytes(seed))

    @classmethod
    def desde_privada_hex(cls, privada_hex: str) -> "Wallet":
        privada = bytes.fromhex(normalizar_hex(privada_hex, 64))
        return cls(Ed25519PrivateKey.from_private_bytes(privada))


def wallet_desde_passphrase(
    passphrase: str,
    node_id: str,
    salt: bytes | None = None,
) -> Wallet:
    """Deriva una wallet determinista con PBKDF2-HMAC-SHA256.

    La passphrase no se guarda. El salt es público y depende del nodo, por lo
    que no es secreto; su objetivo es separar dominios entre nodos.
    """
    if not isinstance(passphrase, str) or not passphrase:
        raise ErrorCripto("La passphrase no puede estar vacía")
    if not isinstance(node_id, str) or not node_id:
        raise ErrorCripto("El id del nodo no puede estar vacío")

    if salt is None:
        salt = hashlib.sha256(f"3deBlock|wallet|{node_id}".encode()).digest()[:16]
    if not isinstance(salt, bytes) or len(salt) < 8:
        raise ErrorCripto("Salt inválido")

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=LONGITUD_CLAVE,
        salt=salt,
        iterations=PBKDF2_ITERACIONES,
    )
    seed = kdf.derive(passphrase.encode("utf-8"))
    return Wallet.desde_seed(seed)


def verificar_firma(
    direccion: str,
    payload: bytes | str | Any,
    firma_hex: str,
) -> bool:
    """Verifica una firma Ed25519. Devuelve False ante cualquier formato raro."""
    try:
        publica = bytes.fromhex(normalizar_hex(direccion, 64))
        firma = bytes.fromhex(normalizar_hex(firma_hex, 128))
        if isinstance(payload, bytes):
            datos = payload
        elif isinstance(payload, str):
            datos = payload.encode("utf-8")
        else:
            datos = canonical_json(payload)
        llave = Ed25519PublicKey.from_public_bytes(publica)
        llave.verify(firma, datos)
        return True
    except (ErrorCripto, ValueError, InvalidSignature, TypeError):
        return False


def hash_declaracion(datos: dict[str, Any]) -> str:
    """Hash canónico del contenido de una declaración (off-chain)."""
    return sha256_hex(canonical_json(datos))


def secreto_aleatorio_hex(longitud: int = 32) -> str:
    return secrets.token_hex(longitud)


def passphrase_de_entorno() -> str:
    """Passphrase de la simulación.

    Si no existe `SIM_PASSPHRASE`, se genera una aleatoria por ejecución. Así no
    hay secretos hardcodeados y las wallets no son reproducibles entre arranques
    salvo que el operador fije la variable.
    """
    valor = os.environ.get("SIM_PASSPHRASE", "").strip()
    return valor or secrets.token_urlsafe(32)
