"""Prueba de participación, sorteo ponderado, votación 2/3 y certificado."""

from __future__ import annotations

import hashlib
import math
import time
from dataclasses import dataclass, field
from typing import Any, Iterable

from .bloque import (
    Bloque,
    CabeceraBloque,
    ErrorBloque,
    HASH_CERO,
    RECOMPENSA_POR_DEFECTO,
    Transaccion,
    merkle_root,
)
from .cripto import canonical_json, verificar_firma

DOMINIO_POS = "3deBlock-pos-v1"
ESTADOS = [
    "INACTIVO",
    "APUESTAS",
    "SORTEO",
    "CANDIDATO",
    "VOTACION",
    "ACEPTADO",
    "RECHAZADO",
    "SUSPENDIDO",
]


class ErrorPoS(ValueError):
    """Error controlado de la ronda PoS."""


@dataclass
class Validator:
    id: str
    direccion: str
    wallet: Any
    stake: float = 0.0
    activo: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "direccion": self.direccion,
            "stake": self.stake,
            "activo": self.activo,
        }


def _finito_positivo(valor: Any) -> bool:
    return (
        isinstance(valor, (int, float))
        and not isinstance(valor, bool)
        and math.isfinite(float(valor))
        and float(valor) > 0
    )


def _direccion_de(valor: Any) -> str:
    if isinstance(valor, str):
        return valor
    if hasattr(valor, "direccion"):
        return str(valor.direccion)
    raise ErrorPoS("Validador sin dirección")


def _payload_voto(pre_hash: str, validador: str, voto: str) -> dict[str, str]:
    return {
        "dominio": DOMINIO_POS,
        "pre_hash": pre_hash,
        "validador": validador,
        "voto": voto,
    }


def firmar_voto(wallet: Any, pre_hash: str, validador: str, voto: str) -> str:
    return wallet.firmar(canonical_json(_payload_voto(pre_hash, validador, voto)))


class ProofOfStake:
    """Valida certificados PoS autocontenidos, sin estado en memoria."""

    def validar_bloque(
        self,
        bloque: Bloque,
        previo: Bloque | None = None,
        validadores: dict[str, Any] | None = None,
    ) -> tuple[bool, str | None]:
        try:
            c = bloque.cabecera
            if c.consenso != "pos":
                return False, "Consenso distinto de PoS"
            if not isinstance(c.pos_proof, dict):
                return False, "Falta pos_proof"
            proof = c.pos_proof
            if previo is not None:
                if c.altura != previo.cabecera.altura + 1:
                    return False, "Altura incorrecta"
                if c.hash_anterior != previo.cabecera.hash:
                    return False, "hash_anterior incorrecto"
            pre_hash = c.calcular_pre_hash()
            if proof.get("pre_hash") != pre_hash:
                return False, "pre_hash del certificado no coincide"
            proposer = proof.get("proposer")
            if not isinstance(proposer, str) or not proposer:
                return False, "Proposer inválido"
            stakes = proof.get("stakes")
            votes = proof.get("votes")
            firmas = proof.get("firmas")
            if not isinstance(stakes, dict) or not stakes:
                return False, "Stakes inválidos"
            if not isinstance(votes, dict) or not votes:
                return False, "Votos inválidos"
            if not isinstance(firmas, dict):
                return False, "Firmas inválidas"
            if proposer not in stakes:
                return False, "El proponente no tiene stake"
            direcciones = {k: _direccion_de(v) for k, v in (validadores or {}).items()}
            if proposer not in direcciones:
                return False, "Proponente desconocido"

            total = 0.0
            for vid, stake in stakes.items():
                if not isinstance(vid, str) or not _finito_positivo(stake):
                    return False, "Apuesta inválida en certificado"
                if vid not in direcciones:
                    return False, f"Validador desconocido: {vid}"
                total += float(stake)
            if total <= 0:
                return False, "Stake total cero"
            if abs(float(proof.get("A", -1)) - total) > 1e-9:
                return False, "A no coincide con las apuestas"

            votos_si = 0.0
            for vid, voto in votes.items():
                if vid not in stakes:
                    return False, "Voto de validador sin stake"
                if voto not in {"si", "no"}:
                    return False, "Voto inválido"
                if voto == "si":
                    votos_si += float(stakes[vid])
            if abs(float(proof.get("V", -1)) - votos_si) > 1e-9:
                return False, "V no coincide con los votos"
            if 3 * votos_si < 2 * total:
                return False, "No alcanza el umbral 2/3"
            if set(firmas) != set(votes):
                return False, "Faltan firmas de votos"

            for vid, voto in votes.items():
                payload = canonical_json(_payload_voto(pre_hash, vid, voto))
                if not verificar_firma(direcciones[vid], payload, firmas[vid]):
                    return False, f"Firma inválida de {vid}"

            if c.calcular_hash() != c.hash:
                return False, "Hash final no coincide"
            if bloque.calcular_merkle_root() != c.merkle_root:
                return False, "Merkle root no coincide"
            bloque.validar_estructura(verificar_firmas=True)
            return True, None
        except (ErrorPoS, ErrorBloque, TypeError, ValueError, KeyError) as exc:
            return False, str(exc)


class RondaPoS:
    """Máquina de estados de una ronda PoS."""

    def __init__(
        self,
        validadores: Iterable[Validator] | dict[str, Validator],
        semilla: str = "",
        numero_bloque: int = 1,
        hash_anterior: str = HASH_CERO,
        transacciones: Iterable[Transaccion] | None = None,
        recompensa: float = RECOMPENSA_POR_DEFECTO,
        deshonesto: bool = False,
        regla_castigo: str = "A",
        alpha: float = 0.5,
        timestamp: float | None = None,
    ) -> None:
        if isinstance(validadores, dict):
            self.validadores = dict(validadores)
        else:
            self.validadores = {v.id: v for v in validadores}
        self.semilla = str(semilla or "")
        self.numero_bloque = int(numero_bloque)
        self.hash_anterior = hash_anterior
        self.transacciones = list(transacciones or [])
        self.recompensa = float(recompensa)
        self.deshonesto = bool(deshonesto)
        self.regla_castigo = regla_castigo if regla_castigo in {"A", "B"} else "A"
        self.alpha = float(alpha)
        self.timestamp = time.time() if timestamp is None else float(timestamp)
        self.estado = "INACTIVO"
        self.historial: list[str] = []
        self.intento = 0
        self.excluidos: set[str] = set()
        self.proponente: Validator | None = None
        self.stakes: dict[str, float] = {}
        self.votos: dict[str, str] = {}
        self.firmas: dict[str, str] = {}
        self.pre_hash: str | None = None
        self.cabecera: CabeceraBloque | None = None
        self.certificado: dict[str, Any] | None = None
        self.resultado: str | None = None
        self.castigados: list[str] = []
        self.penalizaciones: dict[str, float] = {}
        self.error: str | None = None
        self._cambiar("INACTIVO")

    def _cambiar(self, estado: str) -> None:
        if estado not in ESTADOS:
            raise ErrorPoS("Estado PoS inválido")
        self.estado = estado
        self.historial.append(estado)

    def apostar(self, apuestas: dict[str, float]) -> None:
        if self.estado not in {"INACTIVO", "APUESTAS"}:
            raise ErrorPoS("La ronda ya avanzó")
        if not isinstance(apuestas, dict) or not apuestas:
            raise ErrorPoS("No hay apuestas")
        stakes: dict[str, float] = {}
        for vid, monto in apuestas.items():
            validador = self.validadores.get(vid)
            if validador is None:
                raise ErrorPoS(f"Validador desconocido: {vid}")
            if not validador.activo:
                raise ErrorPoS(f"El validador {vid} está inactivo")
            if not _finito_positivo(monto):
                raise ErrorPoS(f"Apuesta inválida para {vid}")
            stakes[vid] = float(monto)
            validador.stake = float(monto)
        self.stakes = stakes
        self._cambiar("APUESTAS")
        if sum(stakes.values()) <= 0:
            raise ErrorPoS("SIN_VALIDADORES")

    def sortear(self) -> Validator:
        if self.estado != "APUESTAS":
            raise ErrorPoS("El sorteo requiere estado APUESTAS")
        self._cambiar("SORTEO")
        total = sum(self.stakes.values())
        if total <= 0:
            raise ErrorPoS("SIN_VALIDADORES")
        orden = sorted(self.stakes)
        intento = 0
        excluidos: set[str] = set()
        while len(excluidos) < len(orden):
            preimagen = f"{self.semilla}|{self.hash_anterior}|{self.numero_bloque}|{intento}"
            digest = hashlib.sha256(preimagen.encode("utf-8")).hexdigest()
            u = int(digest, 16) / float(2**256)
            acumulado = 0.0
            elegido = None
            objetivo = u * total
            for vid in orden:
                acumulado += self.stakes[vid]
                if acumulado > objetivo:
                    elegido = vid
                    break
            if elegido is None:
                elegido = orden[-1]
            if elegido in excluidos:
                excluidos.add(elegido)
                intento += 1
                continue
            self.intento = intento
            self.excluidos = excluidos
            self.proponente = self.validadores[elegido]
            self._cambiar("CANDIDATO")
            self._construir_candidato()
            self._cambiar("VOTACION")
            return self.proponente
        self.error = "SIN_VALIDADORES_ELEGIBLES"
        raise ErrorPoS(self.error)

    def _construir_candidato(self) -> None:
        if self.proponente is None:
            raise ErrorPoS("No hay proponente")
        cabecera = CabeceraBloque(
            version=1,
            altura=self.numero_bloque,
            hash_anterior=self.hash_anterior,
            merkle_root=merkle_root([tx.tx_id for tx in self.transacciones]),
            timestamp=self.timestamp,
            dificultad=0,
            nonce=0,
            minero=self.proponente.direccion,
            recompensa=self.recompensa,
            consenso="pos",
            pos_proof=None,
        )
        cabecera.hash = cabecera.calcular_pre_hash()
        self.cabecera = cabecera
        self.pre_hash = cabecera.hash

    def votar(self, validador_id: str, voto: str, firma: str | None = None) -> None:
        if self.estado != "VOTACION":
            raise ErrorPoS("La ronda no está en votación")
        validador = self.validadores.get(validador_id)
        if validador is None:
            raise ErrorPoS("Validador desconocido")
        if validador_id not in self.stakes or self.stakes[validador_id] <= 0:
            raise ErrorPoS("El validador no tiene stake")
        if voto not in {"si", "no"}:
            raise ErrorPoS("Voto inválido")
        if validador_id in self.votos:
            raise ErrorPoS("Voto duplicado")
        if self.pre_hash is None:
            raise ErrorPoS("No hay candidato")
        if firma is None:
            firma = firmar_voto(validador.wallet, self.pre_hash, validador_id, voto)
        else:
            payload = canonical_json(
                _payload_voto(self.pre_hash, validador_id, voto)
            )
            if not verificar_firma(validador.direccion, payload, firma):
                raise ErrorPoS("Firma de voto inválida")
        self.votos[validador_id] = voto
        self.firmas[validador_id] = firma

    def votar_todos(self, voto: str = "si") -> None:
        for vid in sorted(self.stakes):
            if vid not in self.votos:
                self.votar(vid, voto)

    def tally(self) -> tuple[float, float]:
        A = sum(self.stakes.values())
        V = sum(self.stakes[vid] for vid, voto in self.votos.items() if voto == "si")
        return float(V), float(A)

    def _aplicar_castigo(self) -> None:
        if self.proponente is None or not self.deshonesto:
            return
        vid = self.proponente.id
        apuesta = float(self.stakes.get(vid, 0.0))
        if self.regla_castigo == "A":
            monto = apuesta
        else:
            valor_tx = sum(float(tx.monto) for tx in self.transacciones)
            monto = min(apuesta, self.alpha * valor_tx)
        monto = max(0.0, monto)
        self.penalizaciones[self.proponente.direccion] = monto
        self.proponente.stake = max(0.0, self.proponente.stake - monto)
        self.stakes[vid] = self.proponente.stake
        if self.proponente.stake <= 0:
            self.proponente.activo = False
        self.castigados.append(vid)

    def finalizar(self) -> dict[str, Any]:
        if self.estado != "VOTACION":
            raise ErrorPoS("La ronda no está en votación")
        V, A = self.tally()
        valida = A > 0 and 3 * V >= 2 * A
        if valida:
            if self.cabecera is None or self.proponente is None:
                raise ErrorPoS("Candidato inexistente")
            proof = {
                "proposer": self.proponente.id,
                "pre_hash": self.pre_hash,
                "stakes": {k: float(v) for k, v in sorted(self.stakes.items())},
                "votes": dict(sorted(self.votos.items())),
                "V": V,
                "A": A,
                "firmas": dict(sorted(self.firmas.items())),
            }
            self.cabecera.pos_proof = proof
            self.cabecera.hash = self.cabecera.calcular_hash()
            bloque = Bloque(self.cabecera, self.transacciones)
            ok, motivo = ProofOfStake().validar_bloque(
                bloque,
                None,
                {vid: v.direccion for vid, v in self.validadores.items()},
            )
            if not ok:
                self.resultado = "RECHAZADO"
                self._cambiar("RECHAZADO")
                self.error = motivo
                return {
                    "valida": False,
                    "V": V,
                    "A": A,
                    "bloque": None,
                    "motivo": motivo,
                    "certificado": proof,
                    "castigados": [],
                }
            self.certificado = proof
            self.resultado = "ACEPTADO"
            self._cambiar("ACEPTADO")
            self._aplicar_castigo()
            if not any(v.activo and v.stake > 0 for v in self.validadores.values()):
                self.estado = "SUSPENDIDO"
                self.historial.append("SUSPENDIDO")
            return {
                "valida": True,
                "V": V,
                "A": A,
                "bloque": bloque,
                "motivo": None,
                "certificado": proof,
                "castigados": list(self.castigados),
            }

        self.resultado = "RECHAZADO"
        self._cambiar("RECHAZADO")
        self._aplicar_castigo()
        if not any(v.activo and v.stake > 0 for v in self.validadores.values()):
            self.estado = "SUSPENDIDO"
            self.historial.append("SUSPENDIDO")
        return {
            "valida": False,
            "V": V,
            "A": A,
            "bloque": None,
            "motivo": "No alcanza el umbral 2/3",
            "certificado": None,
            "castigados": list(self.castigados),
        }

    def snapshot(self) -> dict[str, Any]:
        V, A = self.tally()
        return {
            "estado": self.estado,
            "historial": list(self.historial),
            "proponente": self.proponente.id if self.proponente else None,
            "intento": self.intento,
            "V": V,
            "A": A,
            "umbral": A > 0 and 3 * V >= 2 * A,
            "resultado": self.resultado,
            "stakes": dict(sorted(self.stakes.items())),
            "votos": dict(sorted(self.votos.items())),
            "firmas": dict(sorted(self.firmas.items())),
            "pre_hash": self.pre_hash,
            "certificado": self.certificado,
            "castigados": list(self.castigados),
            "deshonesto": self.deshonesto,
            "error": self.error,
            "prioridad": "3V >= 2A",
        }
