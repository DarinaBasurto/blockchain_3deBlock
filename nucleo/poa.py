"""Prueba de autoridad con tres instituciones y firma única por bloque.

El simulador usa las tres primeras wallets (N0, N1 y N2) como autoridades.
Cada bloque lo propone una autoridad por turno y lo firma con Ed25519. La
verificación comprueba la firma, el turno y el encadenamiento.
"""

from __future__ import annotations

from typing import Any, Iterable

from .bloque import Bloque
from .cripto import canonical_json, verificar_firma

DOMINIO_POA = "3deBlock-poa-v1"
NUM_AUTORIDADES = 3


class ErrorPoA(ValueError):
    """Error controlado de la prueba de autoridad."""


def autoridades_de(validadores: dict[str, Any] | Iterable[str] | None) -> list[str]:
    """Devuelve las tres primeras autoridades ordenadas.

    En la simulación el mapa de validadores contiene todos los nodos; el
    consenso PoA usa únicamente los tres primeros. La lista ordenada hace que
    el conjunto sea reproducible entre ejecuciones.
    """
    if validadores is None:
        return []
    if isinstance(validadores, dict):
        ids = list(validadores.keys())
    else:
        ids = list(validadores)
    return sorted({str(v) for v in ids})[:NUM_AUTORIDADES]


def proposer_de(altura: int, autoridades: Iterable[str]) -> str:
    """Turno determinista: el bloque 1 lo propone la primera autoridad."""
    orden = sorted(autoridades)
    if not orden:
        raise ErrorPoA("No hay autoridades")
    return orden[(int(altura) - 1) % len(orden)]


def payload_poa(
    proposer: str,
    altura: int,
    pre_hash: str,
    autoridades: Iterable[str],
) -> dict[str, Any]:
    return {
        "dominio": DOMINIO_POA,
        "proposer": proposer,
        "altura": int(altura),
        "pre_hash": pre_hash,
        "autoridades": sorted(autoridades),
    }


def firmar_poa(
    wallet: Any,
    proposer: str,
    altura: int,
    pre_hash: str,
    autoridades: Iterable[str],
) -> dict[str, Any]:
    """Construye el certificado poa_proof con la firma de la autoridad."""
    orden = sorted(autoridades)
    firma = wallet.firmar(payload_poa(proposer, altura, pre_hash, orden))
    return {
        "proposer": proposer,
        "altura": int(altura),
        "pre_hash": pre_hash,
        "autoridades": orden,
        "firma": firma,
    }


class ProofOfAuthority:
    """Valida un bloque PoA sin depender del estado en memoria."""

    def __init__(self, autoridades: Iterable[str] | None = None) -> None:
        self.autoridades = sorted(autoridades) if autoridades is not None else None

    def validar_bloque(
        self,
        bloque: Bloque,
        previo: Bloque | None = None,
        validadores: dict[str, str] | None = None,
    ) -> tuple[bool, str | None]:
        try:
            c = bloque.cabecera
            if c.consenso != "poa":
                return False, "Consenso distinto de PoA"
            proof = c.poa_proof
            if not isinstance(proof, dict):
                return False, "Falta poa_proof"
            autoridades = self.autoridades or autoridades_de(validadores)
            if len(autoridades) != NUM_AUTORIDADES:
                return False, "Se requieren tres autoridades"
            if proof.get("autoridades") != autoridades:
                return False, "Conjunto de autoridades distinto"
            proposer = proof.get("proposer")
            if proposer not in autoridades:
                return False, "Proposer no autorizado"
            if proposer != proposer_de(c.altura, autoridades):
                return False, "Proposer fuera de turno"
            if proof.get("altura") != c.altura:
                return False, "Altura del certificado no coincide"
            pre_hash = c.calcular_pre_hash()
            if proof.get("pre_hash") != pre_hash:
                return False, "pre_hash del certificado no coincide"
            direcciones = validadores or {}
            if proposer not in direcciones:
                return False, "Dirección del proposer desconocida"
            if not verificar_firma(
                direcciones[proposer],
                payload_poa(proposer, c.altura, pre_hash, autoridades),
                proof.get("firma", ""),
            ):
                return False, "Firma PoA inválida"
            if previo is not None:
                if c.altura != previo.cabecera.altura + 1:
                    return False, "Altura incorrecta"
                if c.hash_anterior != previo.cabecera.hash:
                    return False, "hash_anterior incorrecto"
            if c.calcular_hash() != c.hash:
                return False, "Hash no coincide"
            if bloque.calcular_merkle_root() != c.merkle_root:
                return False, "Merkle root no coincide"
            return True, None
        except (ErrorPoA, TypeError, ValueError) as exc:
            return False, str(exc)


__all__ = [
    "DOMINIO_POA",
    "ErrorPoA",
    "ProofOfAuthority",
    "autoridades_de",
    "firmar_poa",
    "payload_poa",
    "proposer_de",
]
