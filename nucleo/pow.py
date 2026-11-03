"""Prueba de trabajo, carrera de minado y contabilidad de recompensas."""

from __future__ import annotations

import logging
import math
import threading
import time
from typing import Any, Callable, Iterable

from .bloque import (
    Bloque,
    CabeceraBloque,
    ErrorBloque,
    HASH_CERO,
    RECOMPENSA_POR_DEFECTO,
    Transaccion,
    merkle_root,
)

MADUREZ_POR_DEFECTO = 6
TIMEOUT_POR_DEFECTO = 15.0
MAX_INTENTOS_POR_DEFECTO = 5_000_000

logger = logging.getLogger(__name__)


class ProofOfWork:
    def __init__(self, dificultad: int, dificultad_esperada: int | None = None) -> None:
        if not isinstance(dificultad, int) or isinstance(dificultad, bool):
            raise ValueError("Dificultad inválida")
        if not 0 <= dificultad <= 64:
            raise ValueError("Dificultad fuera de rango")
        self.dificultad = dificultad
        self.dificultad_esperada = dificultad_esperada

    def cumple(self, hash_hex: str) -> bool:
        return isinstance(hash_hex, str) and hash_hex.startswith("0" * self.dificultad)

    def validar_bloque(self, bloque: Bloque, previo: Bloque | None = None) -> tuple[bool, str | None]:
        try:
            c = bloque.cabecera
            if c.consenso != "pow":
                return False, "Consenso distinto de PoW"
            if previo is not None:
                if c.altura != previo.cabecera.altura + 1:
                    return False, "Altura incorrecta"
                if c.hash_anterior != previo.cabecera.hash:
                    return False, "hash_anterior incorrecto"
            if self.dificultad_esperada is not None and c.dificultad != self.dificultad_esperada:
                return False, "Dificultad incorrecta"
            if not self.cumple(c.hash):
                return False, "PoW inválido"
            if c.calcular_hash() != c.hash:
                return False, "Hash no coincide"
            if bloque.calcular_merkle_root() != c.merkle_root:
                return False, "Merkle root no coincide"
            return True, None
        except (ErrorBloque, TypeError, ValueError) as exc:
            return False, str(exc)


def compute_balances(
    cadena: Iterable[Bloque],
    madurez: int = MADUREZ_POR_DEFECTO,
    saldos_iniciales: dict[str, float] | None = None,
    penalizaciones: dict[str, float] | None = None,
) -> dict[str, dict[str, float]]:
    """Calcula saldos sin mutar la cadena.

    `saldos_iniciales` y `penalizaciones` usan direcciones como clave.
    """
    if not isinstance(madurez, int) or madurez < 0:
        raise ValueError("Madurez inválida")
    bloques = list(cadena)
    cuentas: dict[str, dict[str, float]] = {}

    def cuenta(direccion: str) -> dict[str, float]:
        if direccion not in cuentas:
            cuentas[direccion] = {
                "disponible": 0.0,
                "pendiente": 0.0,
                "enviado": 0.0,
                "recibido": 0.0,
                "penalizado": 0.0,
            }
        return cuentas[direccion]

    for direccion, monto in (saldos_iniciales or {}).items():
        if isinstance(monto, (int, float)) and math.isfinite(float(monto)) and monto > 0:
            cuenta(direccion)["disponible"] += float(monto)

    altura_punta = bloques[-1].cabecera.altura if bloques else 0
    for bloque in bloques:
        c = bloque.cabecera
        if c.altura == 0:
            continue
        for tx in bloque.transacciones:
            if tx.proposito == "moneda" and float(tx.monto) > 0:
                emisor = cuenta(tx.emisor)
                receptor = cuenta(tx.receptor)
                emisor["disponible"] -= float(tx.monto)
                emisor["enviado"] += float(tx.monto)
                receptor["disponible"] += float(tx.monto)
                receptor["recibido"] += float(tx.monto)

        minero = cuenta(c.minero)
        monto = float(c.recompensa)
        if monto > 0:
            if altura_punta >= c.altura + madurez:
                minero["disponible"] += monto
            else:
                minero["pendiente"] += monto

    for direccion, monto in (penalizaciones or {}).items():
        if isinstance(monto, (int, float)) and math.isfinite(float(monto)) and monto > 0:
            cuenta = cuentas.setdefault(
                direccion,
                {
                    "disponible": 0.0,
                    "pendiente": 0.0,
                    "enviado": 0.0,
                    "recibido": 0.0,
                    "penalizado": 0.0,
                },
            )
            cuenta["penalizado"] += float(monto)
            cuenta["disponible"] = max(0.0, cuenta["disponible"] - float(monto))

    return cuentas


def disponible_de(
    balances: dict[str, dict[str, float]],
    direccion: str,
) -> float:
    return float(balances.get(direccion, {}).get("disponible", 0.0))


class RondaMinado:
    """Carrera PoW coordinada con nonces disjuntos y parada global."""

    def __init__(
        self,
        nodos: Iterable[Any],
        transacciones: Iterable[Transaccion],
        hash_anterior: str,
        altura: int,
        dificultad: int,
        recompensa: float = RECOMPENSA_POR_DEFECTO,
        timeout: float = TIMEOUT_POR_DEFECTO,
        max_intentos: int = MAX_INTENTOS_POR_DEFECTO,
        timestamp: float | None = None,
        on_stats: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        self.nodos = list(nodos)
        self.transacciones = list(transacciones)
        if not self.nodos:
            raise ValueError("Se requiere al menos un nodo")
        if not isinstance(dificultad, int) or not 0 <= dificultad <= 64:
            raise ValueError("Dificultad inválida")
        if timeout <= 0 or max_intentos <= 0:
            raise ValueError("Timeout y max_intentos deben ser positivos")
        self.hash_anterior = hash_anterior
        self.altura = altura
        self.dificultad = dificultad
        self.recompensa = float(recompensa)
        self.timeout = float(timeout)
        self.max_intentos = int(max_intentos)
        self.timestamp = time.time() if timestamp is None else float(timestamp)
        self.on_stats = on_stats
        self.stop_event = threading.Event()
        self.winner_lock = threading.Lock()
        self.candidatos: dict[str, dict[str, Any]] = {}
        self.nonces_probados: dict[str, list[int]] = {
            nodo.id: [] for nodo in self.nodos
        }
        self.stats: dict[str, dict[str, Any]] = {
            nodo.id: {"intentos": 0, "ultimo_hash": "", "estado": "esperando"}
            for nodo in self.nodos
        }
        self._stats_lock = threading.Lock()
        self._inicio = 0.0
        self.ganador: dict[str, Any] | None = None

    def _publicar_stats(self, nodo_id: str, **cambios: Any) -> None:
        with self._stats_lock:
            self.stats[nodo_id].update(cambios)
            snapshot = {
                "nodos": {k: dict(v) for k, v in self.stats.items()},
                "intentos_totales": sum(v["intentos"] for v in self.stats.values()),
                "activa": not self.stop_event.is_set(),
            }
        if self.on_stats:
            try:
                self.on_stats(snapshot)
            except Exception as exc:
                # La UI nunca debe tumbar la carrera por un callback.
                logger.debug("Falló el callback on_stats: %s", exc, exc_info=True)

    def _trabajador(self, indice: int, nodo: Any) -> None:
        total = len(self.nodos)
        cabecera = CabeceraBloque(
            version=1,
            altura=self.altura,
            hash_anterior=self.hash_anterior,
            merkle_root=merkle_root([tx.tx_id for tx in self.transacciones]),
            timestamp=self.timestamp,
            dificultad=self.dificultad,
            nonce=indice,
            minero=nodo.direccion,
            recompensa=self.recompensa,
            consenso="pow",
            pos_proof=None,
        )
        attempts = 0
        self._publicar_stats(nodo.id, estado="minando")
        while not self.stop_event.is_set():
            if time.monotonic() - self._inicio >= self.timeout:
                self._publicar_stats(nodo.id, estado="timeout")
                return
            if attempts >= self.max_intentos:
                self._publicar_stats(nodo.id, estado="agotado")
                return
            cabecera.nonce = indice + attempts * total
            self.nonces_probados[nodo.id].append(cabecera.nonce)
            h = cabecera.calcular_hash()
            attempts += 1
            if h.startswith("0" * self.dificultad):
                cabecera.hash = h
                with self.winner_lock:
                    if nodo.id not in self.candidatos:
                        self.candidatos[nodo.id] = {
                            "nodo_id": nodo.id,
                            "hash": h,
                            "cabecera": cabecera,
                            "intentos": attempts,
                        }
                    self.stop_event.set()
                    self.ganador = self._elegir_ganador_locked()
                self._publicar_stats(
                    nodo.id,
                    intentos=attempts,
                    ultimo_hash=h,
                    estado="ganador",
                )
                return
            if attempts % 500 == 0:
                self._publicar_stats(
                    nodo.id,
                    intentos=attempts,
                    ultimo_hash=h,
                    estado="minando",
                )
        self._publicar_stats(nodo.id, estado="detenido")

    def _elegir_ganador_locked(self) -> dict[str, Any] | None:
        if not self.candidatos:
            return None
        return min(
            self.candidatos.values(),
            key=lambda c: (c["hash"], c["nodo_id"]),
        )

    @staticmethod
    def pick_winner(candidatos: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
        if not candidatos:
            return None
        return min(
            candidatos.values(),
            key=lambda c: (c["hash"], c["nodo_id"]),
        )

    def ejecutar(self) -> dict[str, Any]:
        self._inicio = time.monotonic()
        hilos = [
            threading.Thread(
                target=self._trabajador,
                args=(i, nodo),
                name=f"pow-{nodo.id}",
                daemon=True,
            )
            for i, nodo in enumerate(self.nodos)
        ]
        for hilo in hilos:
            hilo.start()
        limite = self.timeout + 0.5
        for hilo in hilos:
            hilo.join(timeout=limite)
        self.stop_event.set()
        tiempo_ms = int((time.monotonic() - self._inicio) * 1000)
        with self.winner_lock:
            ganador = self._elegir_ganador_locked()
            self.ganador = ganador
        if ganador is None:
            for nodo in self.nodos:
                self._publicar_stats(nodo.id, estado="sin_ganador")
            return {
                "ganador": None,
                "hash": None,
                "cabecera": None,
                "intentos_totales": sum(v["intentos"] for v in self.stats.values()),
                "tiempo_ms": tiempo_ms,
                "error": "timeout",
                "candidatos": {},
            }
        return {
            "ganador": ganador["nodo_id"],
            "hash": ganador["hash"],
            "cabecera": ganador["cabecera"].to_dict(),
            "intentos_totales": sum(v["intentos"] for v in self.stats.values()),
            "tiempo_ms": tiempo_ms,
            "error": None,
            "candidatos": {
                k: {"hash": v["hash"], "intentos": v["intentos"]}
                for k, v in self.candidatos.items()
            },
        }
