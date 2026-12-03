"""Transacciones, bloques, Merkle y validación estructural de la cadena."""

from __future__ import annotations

import math
import time
from typing import Any, Iterable

from .cripto import (
    ErrorCripto,
    canonical_json,
    es_hex,
    sha256_hex,
    verificar_firma,
)

PROPOSITOS = {"moneda", "declaracion"}
TIPOS_DECLARACION = {"inicial", "modificacion", "conclusion"}
RECOMPENSA_POR_DEFECTO = 50.0
HASH_CERO = "0" * 64
REGISTRO = "REGISTRO"
MAX_DATOS_BYTES = 8 * 1024


class ErrorBloque(ValueError):
    """Error de validación de transacción, bloque o cadena."""


def _es_numero_finito(valor: Any) -> bool:
    return (
        isinstance(valor, (int, float))
        and not isinstance(valor, bool)
        and math.isfinite(float(valor))
    )


def _validar_hash_o_registro(valor: Any, permitir_registro: bool = False) -> bool:
    if permitir_registro and valor == REGISTRO:
        return True
    return es_hex(valor, 64)


class Transaccion:
    """Transacción firmada con Ed25519.

    El constructor no verifica la firma para permitir construir casos de prueba
    inválidos; `validar()` es la puerta de entrada del consenso.
    """

    def __init__(
        self,
        emisor: str,
        receptor: str,
        monto: float,
        proposito: str = "moneda",
        datos: dict[str, Any] | None = None,
        timestamp: float | None = None,
        firma: str | None = None,
        tx_id: str | None = None,
    ) -> None:
        self.emisor = emisor
        self.receptor = receptor
        self.monto = monto
        self.proposito = proposito
        self.datos = datos or {}
        self.timestamp = time.time() if timestamp is None else timestamp
        self.firma = firma
        self.tx_id = tx_id or self.calcular_id()

    def payload(self) -> dict[str, Any]:
        return {
            "emisor": self.emisor,
            "receptor": self.receptor,
            "monto": self.monto,
            "proposito": self.proposito,
            "datos": self.datos,
            "timestamp": self.timestamp,
        }

    def calcular_id(self) -> str:
        return sha256_hex(canonical_json(self.payload()))

    def firmar(self, wallet: Any) -> str:
        if wallet.direccion != self.emisor:
            raise ErrorBloque("La wallet no corresponde al emisor")
        self.tx_id = self.calcular_id()
        self.firma = wallet.firmar(self.tx_id)
        return self.firma

    def validar_firma(self) -> bool:
        if not self.firma or not self.tx_id:
            return False
        return verificar_firma(self.emisor, self.tx_id, self.firma)

    def es_declaracion(self) -> bool:
        return self.proposito == "declaracion"

    def clave_declaracion(self) -> tuple[str, int] | None:
        if not self.es_declaracion():
            return None
        try:
            return (self.emisor, int(self.datos["ejercicio"]))
        except (KeyError, TypeError, ValueError):
            return None

    def validar(self, verificar: bool = True) -> bool:
        if not _validar_hash_o_registro(self.emisor):
            raise ErrorBloque("Emisor inválido")
        if not _validar_hash_o_registro(self.receptor, permitir_registro=self.es_declaracion()):
            raise ErrorBloque("Receptor inválido")
        if self.emisor == self.receptor:
            raise ErrorBloque("Emisor y receptor deben ser distintos")
        if self.proposito not in PROPOSITOS:
            raise ErrorBloque("Propósito inválido")
        if not _es_numero_finito(self.monto):
            raise ErrorBloque("Monto no numérico o no finito")
        if self.proposito == "moneda" and float(self.monto) <= 0:
            raise ErrorBloque("El monto de una transacción monetaria debe ser > 0")
        if self.proposito == "declaracion" and float(self.monto) != 0:
            raise ErrorBloque("El monto de una declaración debe ser 0")
        if not isinstance(self.datos, dict):
            raise ErrorBloque("Los datos deben ser un objeto JSON")
        if len(canonical_json(self.datos)) > MAX_DATOS_BYTES:
            raise ErrorBloque("Los datos superan el máximo de 8 KB")
        if not _es_numero_finito(self.timestamp) or float(self.timestamp) <= 0:
            raise ErrorBloque("Timestamp inválido")
        if not es_hex(self.tx_id, 64):
            raise ErrorBloque("tx_id inválido")
        if self.tx_id != self.calcular_id():
            raise ErrorBloque("tx_id no coincide con el contenido")
        if verificar:
            if not es_hex(self.firma, 128):
                raise ErrorBloque("Firma inválida")
            if not self.validar_firma():
                raise ErrorBloque("Firma inválida")
        if self.es_declaracion():
            self._validar_declaracion()
        return True

    def _validar_declaracion(self) -> None:
        tipo = self.datos.get("tipo_declaracion")
        ejercicio = self.datos.get("ejercicio")
        hash_declaracion = self.datos.get("hash_declaracion")
        if tipo not in TIPOS_DECLARACION:
            raise ErrorBloque("tipo_declaracion inválido")
        if (
            not isinstance(ejercicio, int)
            or isinstance(ejercicio, bool)
            or not 2000 <= ejercicio <= 2100
        ):
            raise ErrorBloque("ejercicio inválido")
        if not es_hex(hash_declaracion, 64):
            raise ErrorBloque("hash_declaracion inválido")
        if self.receptor != REGISTRO:
            raise ErrorBloque("Una declaración debe dirigirse a REGISTRO")
        zkp = self.datos.get("zkp")
        if zkp is not None and not isinstance(zkp, dict):
            raise ErrorBloque("zkp inválido")

    def to_dict(self) -> dict[str, Any]:
        return {
            "tx_id": self.tx_id,
            "emisor": self.emisor,
            "receptor": self.receptor,
            "monto": self.monto,
            "proposito": self.proposito,
            "datos": self.datos,
            "timestamp": self.timestamp,
            "firma": self.firma,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Transaccion":
        if not isinstance(data, dict):
            raise ErrorBloque("Transacción inválida")
        return cls(
            emisor=data.get("emisor", ""),
            receptor=data.get("receptor", ""),
            monto=data.get("monto", 0),
            proposito=data.get("proposito", ""),
            datos=data.get("datos", {}),
            timestamp=data.get("timestamp"),
            firma=data.get("firma"),
            tx_id=data.get("tx_id"),
        )


class CabeceraBloque:
    def __init__(
        self,
        version: int = 1,
        altura: int = 0,
        hash_anterior: str = HASH_CERO,
        merkle_root: str = "",
        timestamp: float | None = None,
        dificultad: int = 0,
        nonce: int = 0,
        minero: str = "",
        recompensa: float = 0.0,
        consenso: str = "pow",
        pos_proof: dict[str, Any] | None = None,
        poa_proof: dict[str, Any] | None = None,
        hash: str | None = None,
    ) -> None:
        self.version = version
        self.altura = altura
        self.hash_anterior = hash_anterior
        self.merkle_root = merkle_root
        self.timestamp = time.time() if timestamp is None else timestamp
        self.dificultad = dificultad
        self.nonce = nonce
        self.minero = minero
        self.recompensa = recompensa
        self.consenso = consenso
        self.pos_proof = pos_proof
        self.poa_proof = poa_proof
        self.hash = hash or ""

    def sin_hash(self) -> dict[str, Any]:
        data = {
            "version": self.version,
            "altura": self.altura,
            "hash_anterior": self.hash_anterior,
            "merkle_root": self.merkle_root,
            "timestamp": self.timestamp,
            "dificultad": self.dificultad,
            "nonce": self.nonce,
            "minero": self.minero,
            "recompensa": self.recompensa,
            "consenso": self.consenso,
            "pos_proof": self.pos_proof,
        }
        # No se añade la clave cuando no existe para conservar los hashes de
        # los bloques PoW/PoS anteriores a la incorporación de PoA.
        if self.poa_proof is not None:
            data["poa_proof"] = self.poa_proof
        return data

    def pre_hash_dict(self) -> dict[str, Any]:
        data = self.sin_hash()
        data.pop("pos_proof", None)
        data.pop("poa_proof", None)
        return data

    def calcular_hash(self) -> str:
        return sha256_hex(canonical_json(self.sin_hash()))

    def calcular_pre_hash(self) -> str:
        return sha256_hex(canonical_json(self.pre_hash_dict()))

    def to_dict(self) -> dict[str, Any]:
        data = self.sin_hash()
        data["hash"] = self.hash
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CabeceraBloque":
        if not isinstance(data, dict):
            raise ErrorBloque("Cabecera inválida")
        return cls(
            version=data.get("version", 1),
            altura=data.get("altura", 0),
            hash_anterior=data.get("hash_anterior", HASH_CERO),
            merkle_root=data.get("merkle_root", ""),
            timestamp=data.get("timestamp"),
            dificultad=data.get("dificultad", 0),
            nonce=data.get("nonce", 0),
            minero=data.get("minero", ""),
            recompensa=data.get("recompensa", 0.0),
            consenso=data.get("consenso", "pow"),
            pos_proof=data.get("pos_proof"),
            poa_proof=data.get("poa_proof"),
            hash=data.get("hash"),
        )


class Bloque:
    def __init__(
        self,
        cabecera: CabeceraBloque,
        transacciones: Iterable[Transaccion] | None = None,
    ) -> None:
        self.cabecera = cabecera
        self.transacciones = list(transacciones or [])
        if not self.cabecera.merkle_root:
            self.cabecera.merkle_root = self.calcular_merkle_root()
        if not self.cabecera.hash:
            self.cabecera.hash = self.cabecera.calcular_hash()

    def calcular_merkle_root(self) -> str:
        return merkle_root([tx.tx_id for tx in self.transacciones])

    def recalcular_hash(self) -> str:
        self.cabecera.merkle_root = self.calcular_merkle_root()
        self.cabecera.hash = self.cabecera.calcular_hash()
        return self.cabecera.hash

    def to_dict(self) -> dict[str, Any]:
        return {
            "cabecera": self.cabecera.to_dict(),
            "transacciones": [tx.to_dict() for tx in self.transacciones],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Bloque":
        if not isinstance(data, dict) or "cabecera" not in data:
            raise ErrorBloque("Bloque inválido")
        cabecera = CabeceraBloque.from_dict(data["cabecera"])
        txs = [Transaccion.from_dict(tx) for tx in data.get("transacciones", [])]
        return cls(cabecera, txs)

    def validar_estructura(self, verificar_firmas: bool = True) -> bool:
        c = self.cabecera
        if c.version != 1:
            raise ErrorBloque("Versión de bloque no soportada")
        if not isinstance(c.altura, int) or c.altura < 0:
            raise ErrorBloque("Altura inválida")
        if not es_hex(c.hash_anterior, 64):
            raise ErrorBloque("hash_anterior inválido")
        if not es_hex(c.merkle_root, 64):
            raise ErrorBloque("merkle_root inválido")
        if not es_hex(c.hash, 64):
            raise ErrorBloque("hash inválido")
        if not isinstance(c.dificultad, int) or not 0 <= c.dificultad <= 64:
            raise ErrorBloque("Dificultad inválida")
        if not isinstance(c.nonce, int) or c.nonce < 0:
            raise ErrorBloque("Nonce inválido")
        if c.consenso not in {"pow", "pos", "poa"}:
            raise ErrorBloque("Consenso inválido")
        if not _es_numero_finito(c.recompensa) or float(c.recompensa) < 0:
            raise ErrorBloque("Recompensa inválida")
        if c.altura == 0:
            if c.recompensa != 0:
                raise ErrorBloque("El génesis no tiene recompensa")
        elif float(c.recompensa) != RECOMPENSA_POR_DEFECTO:
            raise ErrorBloque("Recompensa distinta de 50")
        if c.calcular_hash() != c.hash:
            raise ErrorBloque("Hash del bloque no coincide")
        if self.calcular_merkle_root() != c.merkle_root:
            raise ErrorBloque("Merkle root no coincide")
        vistos: set[str] = set()
        for tx in self.transacciones:
            tx.validar(verificar=verificar_firmas)
            if tx.tx_id in vistos:
                raise ErrorBloque("tx_id duplicado en el bloque")
            vistos.add(tx.tx_id)
        return True


def merkle_root(tx_ids: Iterable[str]) -> str:
    nivel = list(tx_ids)
    if not nivel:
        return sha256_hex(b"")
    while len(nivel) > 1:
        if len(nivel) % 2 == 1:
            nivel.append(nivel[-1])
        nivel = [
            sha256_hex(bytes.fromhex(nivel[i]) + bytes.fromhex(nivel[i + 1]))
            for i in range(0, len(nivel), 2)
        ]
    return nivel[0]


def crear_genesis() -> Bloque:
    cabecera = CabeceraBloque(
        version=1,
        altura=0,
        hash_anterior=HASH_CERO,
        merkle_root=merkle_root([]),
        timestamp=0.0,
        dificultad=0,
        nonce=0,
        minero="",
        recompensa=0.0,
        consenso="pow",
        pos_proof=None,
    )
    cabecera.hash = cabecera.calcular_hash()
    return Bloque(cabecera, [])


def hash_bloque(bloque: Bloque) -> str:
    return bloque.cabecera.hash or bloque.recalcular_hash()


def validar_cadena_detalle(
    cadena: list[Bloque] | list[dict[str, Any]],
    dificultad_esperada: int | None = None,
    validadores: dict[str, str] | None = None,
    recompensa: float = RECOMPENSA_POR_DEFECTO,
    autoridades: list[str] | None = None,
) -> tuple[bool, str | None]:
    try:
        bloques = [
            b if isinstance(b, Bloque) else Bloque.from_dict(b) for b in cadena
        ]
        if not bloques:
            return False, "La cadena está vacía"
        genesis = bloques[0]
        if genesis.cabecera.altura != 0:
            return False, "La cadena no empieza en génesis"
        if genesis.cabecera.hash_anterior != HASH_CERO:
            return False, "Génesis con hash_anterior inválido"
        if genesis.cabecera.recompensa != 0:
            return False, "Génesis con recompensa"
        if genesis.cabecera.calcular_hash() != genesis.cabecera.hash:
            return False, "Hash de génesis inválido"
        if genesis.cabecera.merkle_root != merkle_root([]):
            return False, "Merkle de génesis inválido"
        if genesis.transacciones:
            return False, "Génesis con transacciones"

        vistos: set[str] = set()
        iniciales: set[tuple[str, int]] = set()
        for i, bloque in enumerate(bloques):
            c = bloque.cabecera
            if i > 0:
                previo = bloques[i - 1]
                if c.altura != previo.cabecera.altura + 1:
                    return False, f"Altura incorrecta en bloque {c.altura}"
                if c.hash_anterior != previo.cabecera.hash:
                    return False, f"hash_anterior incorrecto en bloque {c.altura}"
                if float(c.recompensa) != float(recompensa):
                    return False, f"Recompensa incorrecta en bloque {c.altura}"
                if c.consenso == "pow":
                    if dificultad_esperada is not None and c.dificultad != dificultad_esperada:
                        return False, f"Dificultad incorrecta en bloque {c.altura}"
                    if not c.hash.startswith("0" * c.dificultad):
                        return False, f"PoW inválido en bloque {c.altura}"
                elif c.consenso == "pos":
                    from .pos import ProofOfStake

                    ok, motivo = ProofOfStake().validar_bloque(
                        bloque, previo, validadores or {}
                    )
                    if not ok:
                        return False, motivo or f"PoS inválido en bloque {c.altura}"
                elif c.consenso == "poa":
                    from .poa import ProofOfAuthority

                    ok, motivo = ProofOfAuthority(autoridades).validar_bloque(
                        bloque, previo, validadores or {}
                    )
                    if not ok:
                        return False, motivo or f"PoA inválido en bloque {c.altura}"
                else:
                    return False, f"Consenso desconocido en bloque {c.altura}"
            else:
                if c.consenso != "pow" or c.dificultad != 0:
                    return False, "Génesis inválido"

            bloque.validar_estructura(verificar_firmas=True)
            for tx in bloque.transacciones:
                if tx.tx_id in vistos:
                    return False, f"tx_id duplicado: {tx.tx_id}"
                vistos.add(tx.tx_id)
                if tx.es_declaracion() and tx.datos.get("tipo_declaracion") == "inicial":
                    clave = tx.clave_declaracion()
                    if clave in iniciales:
                        return False, "Declaración inicial duplicada"
                    iniciales.add(clave)
        return True, None
    except (ErrorBloque, ErrorCripto, TypeError, ValueError, KeyError) as exc:
        return False, str(exc)


def validar_cadena(
    cadena: list[Bloque] | list[dict[str, Any]],
    dificultad_esperada: int | None = None,
    validadores: dict[str, str] | None = None,
    recompensa: float = RECOMPENSA_POR_DEFECTO,
    autoridades: list[str] | None = None,
) -> bool:
    ok, _ = validar_cadena_detalle(
        cadena,
        dificultad_esperada=dificultad_esperada,
        validadores=validadores,
        recompensa=recompensa,
        autoridades=autoridades,
    )
    return ok


def seleccionar_cadena(cadenas: Iterable[list[Bloque]]) -> list[Bloque] | None:
    mejor: list[Bloque] | None = None
    for cadena in cadenas:
        if mejor is None or len(cadena) > len(mejor):
            mejor = list(cadena)
    return mejor
