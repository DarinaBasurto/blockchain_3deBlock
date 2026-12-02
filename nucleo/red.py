"""Nodos, red simulada en memoria y estado de la simulación."""

from __future__ import annotations

import copy
import math
import threading
import time
from typing import Any, Iterable

from .bloque import (
    Bloque,
    CabeceraBloque,
    ErrorBloque,
    HASH_CERO,
    RECOMPENSA_POR_DEFECTO,
    REGISTRO,
    Transaccion,
    crear_genesis,
    merkle_root,
    validar_cadena_detalle,
)
from .cripto import Wallet, canonical_json, passphrase_de_entorno, wallet_desde_passphrase
from .poa import ProofOfAuthority, autoridades_de, firmar_poa, proposer_de
from .pos import RondaPoS, Validator
from .pow import (
    MADUREZ_POR_DEFECTO,
    RondaMinado,
    compute_balances,
)
from .zkp import zkp_de_declaracion

MAX_EVENTOS = 500
MAX_BLOQUES_SNAPSHOT = 20


class ErrorSimulacion(ValueError):
    def __init__(self, codigo: str, mensaje: str, http: int = 400) -> None:
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje
        self.http = http


class Nodo:
    def __init__(self, node_id: str, wallet: Wallet) -> None:
        self.id = node_id
        self.wallet = wallet
        self.cadena: list[Bloque] = [crear_genesis()]
        self.mempool: list[Transaccion] = []

    @property
    def direccion(self) -> str:
        return self.wallet.direccion

    @property
    def altura(self) -> int:
        return self.cadena[-1].cabecera.altura

    @property
    def ultimo_hash(self) -> str:
        return self.cadena[-1].cabecera.hash

    def agregar_transaccion(self, tx: Transaccion) -> None:
        if all(t.tx_id != tx.tx_id for t in self.mempool):
            self.mempool.append(tx)

    def recibir_transaccion(self, tx: Transaccion) -> None:
        self.agregar_transaccion(copy.deepcopy(tx))

    def recibir_bloque(
        self,
        bloque: Bloque,
        validadores: dict[str, str] | None = None,
    ) -> tuple[bool, str | None]:
        if bloque.cabecera.hash_anterior != self.ultimo_hash:
            return False, "hash_anterior no coincide con la punta"
        if bloque.cabecera.hash in {b.cabecera.hash for b in self.cadena}:
            return False, "Bloque duplicado"
        if bloque.cabecera.consenso == "pow":
            from .pow import ProofOfWork

            ok, motivo = ProofOfWork(bloque.cabecera.dificultad).validar_bloque(
                bloque, self.cadena[-1]
            )
        elif bloque.cabecera.consenso == "pos":
            from .pos import ProofOfStake

            ok, motivo = ProofOfStake().validar_bloque(
                bloque, self.cadena[-1], validadores or {}
            )
        elif bloque.cabecera.consenso == "poa":
            ok, motivo = ProofOfAuthority().validar_bloque(
                bloque, self.cadena[-1], validadores or {}
            )
        else:
            ok, motivo = False, "Consenso desconocido"
        if not ok:
            return False, motivo
        self.cadena.append(bloque)
        ids = {tx.tx_id for tx in bloque.transacciones}
        self.mempool = [tx for tx in self.mempool if tx.tx_id not in ids]
        return True, None

    def recibir_cadena(
        self,
        cadena: list[Bloque],
        dificultad: int | None = None,
        validadores: dict[str, str] | None = None,
    ) -> tuple[bool, str | None]:
        ok, motivo = validar_cadena_detalle(
            cadena,
            dificultad_esperada=dificultad,
            validadores=validadores,
        )
        if not ok:
            return False, motivo
        if len(cadena) > len(self.cadena):
            self.cadena = copy.deepcopy(cadena)
            return True, None
        return False, "La cadena recibida no es más larga"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "direccion": self.direccion,
            "altura": self.altura,
            "mempool": len(self.mempool),
            "ultimo_hash": self.ultimo_hash,
        }


class Red:
    def __init__(self) -> None:
        self.nodos: dict[str, Nodo] = {}

    def registrar(self, nodo: Nodo) -> None:
        self.nodos[nodo.id] = nodo

    def difundir_transaccion(self, tx: Transaccion, origen: str | None = None) -> None:
        for nodo in self.nodos.values():
            if origen is None or nodo.id != origen:
                nodo.recibir_transaccion(tx)

    def difundir_bloque(
        self,
        bloque: Bloque,
        origen: str | None = None,
        validadores: dict[str, str] | None = None,
    ) -> dict[str, tuple[bool, str | None]]:
        resultados: dict[str, tuple[bool, str | None]] = {}
        for nodo in self.nodos.values():
            if origen is not None and nodo.id == origen:
                resultados[nodo.id] = (True, "origen")
                continue
            resultados[nodo.id] = nodo.recibir_bloque(
                copy.deepcopy(bloque), validadores=validadores
            )
        return resultados


class Simulacion:
    def __init__(
        self,
        num_nodes: int = 10,
        dificultad: int = 4,
        modo: str = "pow",
        semilla: str = "demo-2026",
        passphrase: str | None = None,
        recompensa: float = RECOMPENSA_POR_DEFECTO,
        madurez: int = MADUREZ_POR_DEFECTO,
    ) -> None:
        self._validar_config(num_nodes, dificultad, modo, semilla, api=False)
        self.passphrase = passphrase or passphrase_de_entorno()
        self.config = {
            "num_nodes": int(num_nodes),
            "dificultad": int(dificultad),
            "modo": modo,
            "semilla": semilla,
            "recompensa": float(recompensa),
            "madurez": int(madurez),
            "regla_castigo": "A",
            "alpha": 0.5,
        }
        self._lock = threading.RLock()
        self._hilo_minado: threading.Thread | None = None
        self._ronda_pow: RondaMinado | None = None
        self._construir()

    @staticmethod
    def _validar_config(
        num_nodes: Any,
        dificultad: Any,
        modo: Any,
        semilla: Any,
        api: bool = True,
    ) -> None:
        if not isinstance(num_nodes, int) or isinstance(num_nodes, bool):
            raise ErrorSimulacion("CONFIG_INVALIDA", "num_nodes debe ser entero")
        if not 10 <= num_nodes <= 20:
            raise ErrorSimulacion("CONFIG_INVALIDA", "num_nodes debe estar entre 10 y 20")
        if not isinstance(dificultad, int) or isinstance(dificultad, bool):
            raise ErrorSimulacion("CONFIG_INVALIDA", "dificultad debe ser entero")
        limite = (3, 5) if api else (0, 64)
        if not limite[0] <= dificultad <= limite[1]:
            raise ErrorSimulacion(
                "CONFIG_INVALIDA",
                f"dificultad debe estar entre {limite[0]} y {limite[1]}",
            )
        if modo not in {"pow", "pos", "poa"}:
            raise ErrorSimulacion("CONFIG_INVALIDA", "modo debe ser pow, pos o poa")
        if not isinstance(semilla, str) or len(semilla) > 64:
            raise ErrorSimulacion("CONFIG_INVALIDA", "semilla inválida")

    def _construir(self) -> None:
        n = self.config["num_nodes"]
        self.red = Red()
        self.wallets: dict[str, Wallet] = {}
        self.nodos: list[Nodo] = []
        self.validadores: dict[str, Validator] = {}
        for i in range(n):
            node_id = f"N{i}"
            wallet = wallet_desde_passphrase(self.passphrase, node_id)
            self.wallets[node_id] = wallet
            nodo = Nodo(node_id, wallet)
            self.red.registrar(nodo)
            self.nodos.append(nodo)
            self.validadores[node_id] = Validator(
                id=node_id,
                direccion=wallet.direccion,
                wallet=wallet,
                stake=0.0,
                activo=True,
            )
        self.saldos_iniciales = {
            self.wallets["N0"].direccion: 500.0,
            self.wallets["N1"].direccion: 200.0,
            self.wallets["N2"].direccion: 200.0,
        }
        self.penalizaciones: dict[str, float] = {}
        self._recompensas_acreditadas: set[tuple[int, str]] = set()
        self.eventos: list[dict[str, Any]] = []
        self._evento_id = 0
        self.stats_nodos: dict[str, dict[str, Any]] = {
            nodo.id: {"intentos": 0, "ultimo_hash": "", "estado": "inactivo"}
            for nodo in self.nodos
        }
        self.mineria = {
            "activa": False,
            "ganador": None,
            "intentos_totales": 0,
            "tiempo_ms": 0,
            "error": None,
            "hash": None,
            "altura": None,
        }
        self.pos: RondaPoS | None = None
        self.autoridades = autoridades_de(self.validadores)
        self.poa: dict[str, Any] = {
            "estado": "INACTIVO",
            "proponente": None,
            "altura": None,
            "autoridades": list(self.autoridades),
            "firmas": [],
            "certificado": None,
            "error": None,
        }
        self.cadena_valida = True
        self.motivo_invalidez: str | None = None
        self._hilo_minado = None
        self._ronda_pow = None
        self._evento("config", "Simulación inicializada", datos=dict(self.config))

    # ------------------------------------------------------------------
    # Eventos y utilidades
    # ------------------------------------------------------------------
    def _evento(
        self,
        tipo: str,
        mensaje: str,
        nodo: str | None = None,
        altura: int | None = None,
        datos: dict[str, Any] | None = None,
    ) -> None:
        with self._lock:
            self._evento_id += 1
            self.eventos.append(
                {
                    "id": self._evento_id,
                    "ts": time.time(),
                    "tipo": tipo,
                    "mensaje": mensaje,
                    "nodo": nodo,
                    "altura": altura,
                    "datos": datos or {},
                }
            )
            if len(self.eventos) > MAX_EVENTOS:
                self.eventos = self.eventos[-MAX_EVENTOS:]

    def evento(self, tipo: str, mensaje: str, **kwargs: Any) -> None:
        self._evento(tipo, mensaje, **kwargs)

    def _balances(self) -> dict[str, dict[str, float]]:
        return compute_balances(
            self.nodos[0].cadena,
            madurez=self.config["madurez"],
            saldos_iniciales=self.saldos_iniciales,
            penalizaciones=self.penalizaciones,
        )

    def _stakes_bloqueados(self) -> dict[str, float]:
        """Apuestas comprometidas en una ronda PoS todavía abierta."""
        if self.pos is None or self.pos.estado not in {
            "APUESTAS",
            "SORTEO",
            "CANDIDATO",
            "VOTACION",
        }:
            return {}
        bloqueados: dict[str, float] = {}
        for validador_id, stake in self.pos.stakes.items():
            validador = self.validadores.get(validador_id)
            if validador is not None and stake > 0:
                bloqueados[validador.direccion] = (
                    bloqueados.get(validador.direccion, 0.0) + float(stake)
                )
        return bloqueados

    def _validadores_map(self) -> dict[str, str]:
        return {vid: v.direccion for vid, v in self.validadores.items()}

    def _validar_cadena_actual(self) -> tuple[bool, str | None]:
        return validar_cadena_detalle(
            self.nodos[0].cadena,
            dificultad_esperada=self.config["dificultad"]
            if self.config["modo"] == "pow"
            else None,
            validadores=self._validadores_map(),
            autoridades=self.autoridades,
        )

    def resolver_emisor(self, valor: str) -> str | None:
        if valor in self.wallets:
            return self.wallets[valor].direccion
        if isinstance(valor, str) and len(valor) == 64:
            for wallet in self.wallets.values():
                if wallet.direccion == valor:
                    return valor
        return None

    def wallet_de(self, valor: str) -> Wallet | None:
        if valor in self.wallets:
            return self.wallets[valor]
        for wallet in self.wallets.values():
            if wallet.direccion == valor:
                return wallet
        return None

    # ------------------------------------------------------------------
    # Transacciones
    # ------------------------------------------------------------------
    def validar_transaccion(self, tx: Transaccion) -> tuple[bool, str | None, str | None]:
        try:
            tx.validar(verificar=True)
        except (ErrorBloque, ValueError) as exc:
            return False, "TX_INVALIDA", str(exc)
        if tx.emisor not in {w.direccion for w in self.wallets.values()}:
            return False, "EMISOR_DESCONOCIDO", "El emisor no es una wallet de la simulación"
        if tx.proposito == "moneda":
            if tx.receptor == REGISTRO:
                return False, "TX_INVALIDA", "Receptor inválido"
        if tx.proposito == "declaracion":
            ok, motivo = zkp_de_declaracion(tx.datos, tx.emisor)
            if not ok:
                return False, "ZKP_INVALIDA", motivo or "Prueba ZKP inválida"
            if tx.datos.get("tipo_declaracion") == "inicial":
                for bloque in self.nodos[0].cadena:
                    for existente in bloque.transacciones:
                        if (
                            existente.es_declaracion()
                            and existente.emisor == tx.emisor
                            and existente.datos.get("tipo_declaracion") == "inicial"
                            and existente.datos.get("ejercicio") == tx.datos.get("ejercicio")
                        ):
                            return False, "DECLARACION_DUPLICADA", "Ya existe una declaración inicial"
                for existente in self.nodos[0].mempool:
                    if (
                        existente.es_declaracion()
                        and existente.emisor == tx.emisor
                        and existente.datos.get("tipo_declaracion") == "inicial"
                        and existente.datos.get("ejercicio") == tx.datos.get("ejercicio")
                    ):
                        return False, "DECLARACION_DUPLICADA", "Declaración inicial en mempool"
            else:
                existe = False
                for bloque in self.nodos[0].cadena:
                    for existente in bloque.transacciones:
                        if (
                            existente.es_declaracion()
                            and existente.emisor == tx.emisor
                            and existente.datos.get("ejercicio") == tx.datos.get("ejercicio")
                        ):
                            existe = True
                            break
                if not existe:
                    return False, "DECLARACION_NO_EXISTE", "No existe declaración inicial previa"

        balances = self._balances()
        disponible = float(
            balances.get(tx.emisor, {}).get("disponible", 0.0)
        )
        disponible -= self._stakes_bloqueados().get(tx.emisor, 0.0)
        disponible = max(0.0, disponible)
        if tx.proposito == "moneda":
            pendiente = sum(
                float(t.monto)
                for t in self.nodos[0].mempool
                if t.emisor == tx.emisor and t.proposito == "moneda"
            )
            if float(tx.monto) + pendiente > disponible + 1e-9:
                codigo = "DOBLE_GASTO" if pendiente > 0 else "SALDO_INSUFICIENTE"
                return False, codigo, "Saldo disponible insuficiente"
        for bloque in self.nodos[0].cadena:
            for existente in bloque.transacciones:
                if existente.tx_id == tx.tx_id:
                    return False, "DUPLICADO", "La transacción ya está en la cadena"
        for existente in self.nodos[0].mempool:
            if existente.tx_id == tx.tx_id:
                return False, "DUPLICADO", "La transacción ya está en mempool"
        return True, None, None

    def agregar_transaccion(
        self, tx: Transaccion, origen: str | None = None
    ) -> tuple[bool, str | None, str | None]:
        with self._lock:
            ok, codigo, motivo = self.validar_transaccion(tx)
            if not ok:
                self._evento(
                    "tx_rejected",
                    f"Transacción rechazada: {motivo}",
                    datos={"codigo": codigo, "tx_id": tx.tx_id},
                )
                return False, codigo, motivo
            self.nodos[0].agregar_transaccion(tx)
            self.red.difundir_transaccion(tx, origen=origen or self.nodos[0].id)
            self._evento(
                "tx",
                f"Transacción aceptada ({tx.proposito})",
                nodo=origen,
                datos={"tx_id": tx.tx_id, "monto": tx.monto},
            )
            return True, None, None

    # ------------------------------------------------------------------
    # PoW
    # ------------------------------------------------------------------
    def _on_stats(self, snapshot: dict[str, Any]) -> None:
        with self._lock:
            for node_id, datos in snapshot.get("nodos", {}).items():
                if node_id in self.stats_nodos:
                    self.stats_nodos[node_id].update(
                        {
                            "intentos": datos.get("intentos", 0),
                            "ultimo_hash": datos.get("ultimo_hash", ""),
                            "estado": datos.get("estado", "inactivo"),
                        }
                    )
            self.mineria["intentos_totales"] = snapshot.get("intentos_totales", 0)

    def iniciar_minado(self) -> dict[str, Any]:
        with self._lock:
            if self.config["modo"] != "pow":
                raise ErrorSimulacion("MODO_INVALIDO", "El modo actual no es PoW", 409)
            if self.mineria.get("activa"):
                raise ErrorSimulacion("MINERIA_ACTIVA", "Ya hay una ronda de minado", 409)
            if self.pos and self.pos.estado in {"APUESTAS", "SORTEO", "CANDIDATO", "VOTACION"}:
                raise ErrorSimulacion("POS_ACTIVA", "Hay una ronda PoS activa", 409)
            txs_por_id: dict[str, Transaccion] = {}
            for nodo in self.nodos:
                for tx in nodo.mempool:
                    txs_por_id[tx.tx_id] = tx
            txs = list(txs_por_id.values())
            punta = self.nodos[0].cadena[-1]
            ronda = RondaMinado(
                nodos=self.nodos,
                transacciones=txs,
                hash_anterior=punta.cabecera.hash,
                altura=punta.cabecera.altura + 1,
                dificultad=self.config["dificultad"],
                recompensa=self.config["recompensa"],
                on_stats=self._on_stats,
            )
            self._ronda_pow = ronda
            self.mineria.update(
                {
                    "activa": True,
                    "ganador": None,
                    "intentos_totales": 0,
                    "tiempo_ms": 0,
                    "error": None,
                    "hash": None,
                    "altura": punta.cabecera.altura + 1,
                }
            )
            self._evento(
                "mine_start",
                f"Minado iniciado con {len(txs)} transacción(es)",
                datos={"altura": punta.cabecera.altura + 1},
            )
            hilo = threading.Thread(
                target=self._coordinar_minado,
                args=(ronda, txs),
                name="pow-coordinador",
                daemon=True,
            )
            self._hilo_minado = hilo
            hilo.start()
            return {"activa": True, "txs": len(txs)}

    def _coordinar_minado(self, ronda: RondaMinado, txs: list[Transaccion]) -> None:
        try:
            resultado = ronda.ejecutar()
            with self._lock:
                self.mineria["ganador"] = resultado.get("ganador")
                self.mineria["intentos_totales"] = resultado.get("intentos_totales", 0)
                self.mineria["tiempo_ms"] = resultado.get("tiempo_ms", 0)
                self.mineria["error"] = resultado.get("error")
                if resultado.get("ganador"):
                    cabecera = CabeceraBloque.from_dict(resultado["cabecera"])
                    bloque = Bloque(cabecera, txs)
                    from .pow import ProofOfWork

                    ok, motivo = ProofOfWork(self.config["dificultad"]).validar_bloque(
                        bloque, self.nodos[0].cadena[-1]
                    )
                    if ok:
                        validadores = self._validadores_map()
                        self.red.difundir_bloque(bloque, validadores=validadores)
                        self.mineria["hash"] = bloque.cabecera.hash
                        self._registrar_bloque(
                            bloque,
                            "pow",
                            resultado.get("ganador"),
                            resultado.get("intentos_totales", 0),
                        )
                        self._evento(
                            "mine_win",
                            f"{resultado['ganador']} ganó la carrera PoW",
                            nodo=resultado.get("ganador"),
                            altura=bloque.cabecera.altura,
                            datos={"hash": bloque.cabecera.hash},
                        )
                    else:
                        self._evento(
                            "mine_rejected",
                            f"Bloque ganador rechazado: {motivo}",
                            datos={"motivo": motivo},
                        )
                else:
                    self._evento(
                        "mine_timeout",
                        "Minado sin ganador por timeout",
                        datos={"intentos": resultado.get("intentos_totales", 0)},
                    )
        except Exception as exc:  # la ronda nunca debe tumbar el servidor
            with self._lock:
                self.mineria["error"] = str(exc)
                self._evento("mine_rejected", f"Error controlado de minado: {exc}")
        finally:
            with self._lock:
                self.mineria["activa"] = False
                self._ronda_pow = None
                self._hilo_minado = None

    # ------------------------------------------------------------------
    # PoA
    # ------------------------------------------------------------------
    def proponer_bloque_poa(self) -> dict[str, Any]:
        """Crea, firma y difunde el siguiente bloque con la autoridad de turno."""
        with self._lock:
            if self.config["modo"] != "poa":
                raise ErrorSimulacion("MODO_INVALIDO", "El modo actual no es PoA", 409)
            if self.mineria.get("activa"):
                raise ErrorSimulacion("MINERIA_ACTIVA", "Hay una ronda PoW activa", 409)
            if self._pos_activa():
                raise ErrorSimulacion("POS_ACTIVA", "Hay una ronda PoS activa", 409)
            punta = self.nodos[0].cadena[-1]
            altura = punta.cabecera.altura + 1
            proposer = proposer_de(altura, self.autoridades)
            wallet = self.wallets[proposer]
            txs_por_id: dict[str, Transaccion] = {}
            for nodo in self.nodos:
                for tx in nodo.mempool:
                    txs_por_id[tx.tx_id] = tx
            txs = list(txs_por_id.values())
            cabecera = CabeceraBloque(
                version=1,
                altura=altura,
                hash_anterior=punta.cabecera.hash,
                merkle_root=merkle_root([tx.tx_id for tx in txs]),
                timestamp=time.time(),
                dificultad=0,
                nonce=0,
                minero=wallet.direccion,
                recompensa=self.config["recompensa"],
                consenso="poa",
                pos_proof=None,
                poa_proof=None,
            )
            bloque = Bloque(cabecera, txs)
            pre_hash = cabecera.calcular_pre_hash()
            cabecera.poa_proof = firmar_poa(
                wallet, proposer, altura, pre_hash, self.autoridades
            )
            cabecera.hash = cabecera.calcular_hash()
            ok, motivo = ProofOfAuthority(self.autoridades).validar_bloque(
                bloque, punta, self._validadores_map()
            )
            if not ok:
                self.poa.update(
                    {
                        "estado": "RECHAZADO",
                        "proponente": proposer,
                        "altura": altura,
                        "firmas": [],
                        "certificado": None,
                        "error": motivo,
                    }
                )
                raise ErrorSimulacion("POA_INVALIDA", motivo or "Bloque PoA inválido", 409)
            self.red.difundir_bloque(bloque, validadores=self._validadores_map())
            self._registrar_bloque(bloque, "poa", proposer, 0)
            self.poa.update(
                {
                    "estado": "ACEPTADO",
                    "proponente": proposer,
                    "altura": altura,
                    "autoridades": list(self.autoridades),
                    "firmas": [proposer],
                    "certificado": dict(cabecera.poa_proof),
                    "error": None,
                }
            )
            self._evento(
                "poa_block",
                f"{proposer} propuso y firmó el bloque {altura}",
                nodo=proposer,
                altura=altura,
                datos={"hash": cabecera.hash, "consenso": "poa"},
            )
            return {"bloque": bloque.to_dict(), "poa": dict(self.poa)}

    def _registrar_bloque(
        self,
        bloque: Bloque,
        consenso: str,
        ganador: str | None,
        intentos: int,
    ) -> None:
        self._actualizar_validez()
        self._evento(
            "block",
            f"Bloque {bloque.cabecera.altura} aceptado por {ganador or consenso.upper()}",
            nodo=ganador,
            altura=bloque.cabecera.altura,
            datos={"hash": bloque.cabecera.hash, "consenso": consenso},
        )
        punta = self.nodos[0].cadena[-1].cabecera.altura
        minero = bloque.cabecera.minero
        if punta < bloque.cabecera.altura + self.config["madurez"]:
            self._evento(
                "reward_pending",
                f"Recompensa de {bloque.cabecera.altura} pendiente para {ganador or 'PoS'}",
                nodo=ganador,
                altura=bloque.cabecera.altura,
                datos={"minero": minero, "monto": bloque.cabecera.recompensa},
            )
        for b in self.nodos[0].cadena:
            h = b.cabecera.altura
            clave = (h, b.cabecera.minero)
            if h > 0 and punta >= h + self.config["madurez"] and clave not in self._recompensas_acreditadas:
                self._recompensas_acreditadas.add(clave)
                self._evento(
                    "reward_credited",
                    f"Recompensa del bloque {h} acreditada",
                    altura=h,
                    datos={"minero": b.cabecera.minero, "monto": b.cabecera.recompensa},
                )

    def _actualizar_validez(self) -> None:
        ok, motivo = self._validar_cadena_actual()
        self.cadena_valida = ok
        self.motivo_invalidez = motivo

    def detener_minado(self) -> bool:
        with self._lock:
            ronda = self._ronda_pow
            hilo = self._hilo_minado
            if ronda is not None:
                ronda.stop_event.set()
        if hilo is not None and hilo.is_alive():
            hilo.join(timeout=5.0)
            if hilo.is_alive():
                return False
        with self._lock:
            self.mineria["activa"] = False
            self._ronda_pow = None
            self._hilo_minado = None
        return True

    # ------------------------------------------------------------------
    # PoS
    # ------------------------------------------------------------------
    def _pos_activa(self) -> bool:
        return bool(
            self.pos
            and self.pos.estado in {"APUESTAS", "SORTEO", "CANDIDATO", "VOTACION"}
        )

    def iniciar_pos(
        self,
        apuestas: dict[str, float],
        deshonesto: bool = False,
    ) -> dict[str, Any]:
        with self._lock:
            if self.config["modo"] != "pos":
                raise ErrorSimulacion("MODO_INVALIDO", "El modo actual no es PoS", 409)
            if self.mineria.get("activa"):
                raise ErrorSimulacion("MINERIA_ACTIVA", "Hay una ronda PoW activa", 409)
            if self._pos_activa():
                raise ErrorSimulacion("POS_ACTIVA", "Ya hay una ronda PoS activa", 409)
            balances = self._balances()
            for vid, monto in apuestas.items():
                validador = self.validadores.get(vid)
                if validador is None:
                    raise ErrorSimulacion("POS_INVALIDA", f"Validador desconocido: {vid}")
                if not validador.activo:
                    raise ErrorSimulacion("POS_INVALIDA", f"Validador inactivo: {vid}")
                if not isinstance(monto, (int, float)) or isinstance(monto, bool) or not math.isfinite(float(monto)) or float(monto) <= 0:
                    raise ErrorSimulacion("POS_INVALIDA", f"Apuesta inválida para {vid}")
                disponible = float(balances.get(validador.direccion, {}).get("disponible", 0.0))
                if float(monto) > disponible + 1e-9:
                    raise ErrorSimulacion("POS_INVALIDA", f"Apuesta mayor que el saldo de {vid}")
            punta = self.nodos[0].cadena[-1]
            txs = list(self.nodos[0].mempool)
            ronda = RondaPoS(
                validadores=self.validadores,
                semilla=self.config["semilla"],
                numero_bloque=punta.cabecera.altura + 1,
                hash_anterior=punta.cabecera.hash,
                transacciones=txs,
                recompensa=self.config["recompensa"],
                deshonesto=deshonesto,
                regla_castigo=self.config["regla_castigo"],
                alpha=self.config["alpha"],
            )
            try:
                ronda.apostar(apuestas)
                ronda.sortear()
            except ValueError as exc:
                raise ErrorSimulacion("POS_INVALIDA", str(exc), 409) from exc
            self.pos = ronda
            self._evento(
                "pos_state",
                f"Ronda PoS en {ronda.estado}; proponente {ronda.proponente.id}",
                nodo=ronda.proponente.id if ronda.proponente else None,
                datos=ronda.snapshot(),
            )
            return ronda.snapshot()

    def votar_pos(self, validador: str, voto: str) -> dict[str, Any]:
        with self._lock:
            if not self.pos:
                raise ErrorSimulacion("POS_INACTIVA", "No hay ronda PoS", 409)
            if self.pos.estado != "VOTACION":
                raise ErrorSimulacion("POS_ESTADO_INVALIDO", "La ronda no está en votación", 409)
            try:
                if validador == "todos":
                    self.pos.votar_todos(voto)
                else:
                    self.pos.votar(validador, voto)
            except ValueError as exc:
                raise ErrorSimulacion("POS_INVALIDA", str(exc), 409) from exc
            self._evento(
                "pos_vote",
                f"Voto {voto} de {validador}",
                nodo=None if validador == "todos" else validador,
                datos={"V": self.pos.tally()[0], "A": self.pos.tally()[1]},
            )
            return self.pos.snapshot()

    def finalizar_pos(self) -> dict[str, Any]:
        with self._lock:
            if not self.pos:
                raise ErrorSimulacion("POS_INACTIVA", "No hay ronda PoS", 409)
            if self.pos.estado != "VOTACION":
                raise ErrorSimulacion("POS_ESTADO_INVALIDO", "La ronda no está en votación", 409)
            resultado = self.pos.finalizar()
            if resultado["valida"] and resultado.get("bloque") is not None:
                bloque = resultado["bloque"]
                self.red.difundir_bloque(
                    bloque, validadores=self._validadores_map()
                )
                self._registrar_bloque(
                    bloque,
                    "pos",
                    self.pos.proponente.id if self.pos.proponente else None,
                    0,
                )
                self._evento(
                    "pos_accepted",
                    f"Bloque PoS {bloque.cabecera.altura} aceptado",
                    nodo=self.pos.proponente.id if self.pos.proponente else None,
                    altura=bloque.cabecera.altura,
                    datos={"hash": bloque.cabecera.hash},
                )
            else:
                for direccion, monto in self.pos.penalizaciones.items():
                    self.penalizaciones[direccion] = self.penalizaciones.get(direccion, 0.0) + monto
                self._evento(
                    "pos_rejected",
                    f"Ronda PoS rechazada: {resultado.get('motivo')}",
                    datos={"V": resultado.get("V"), "A": resultado.get("A")},
                )
                if resultado.get("castigados"):
                    self._evento(
                        "slash",
                        f"Castigados: {', '.join(resultado['castigados'])}",
                        datos={"castigados": resultado["castigados"]},
                    )
                if self.pos.estado == "SUSPENDIDO":
                    self._evento(
                        "pos_state",
                        "PoS suspendido: no quedan validadores con stake",
                    )
            salida = dict(resultado)
            if isinstance(salida.get("bloque"), Bloque):
                salida["bloque"] = salida["bloque"].to_dict()
            return {
                **salida,
                "estado": self.pos.estado,
                "snapshot": self.pos.snapshot(),
            }

    # ------------------------------------------------------------------
    # Configuración, reset y alteración
    # ------------------------------------------------------------------
    def configurar(
        self,
        num_nodes: int,
        dificultad: int,
        modo: str,
        semilla: str,
    ) -> dict[str, Any]:
        self._validar_config(num_nodes, dificultad, modo, semilla, api=True)
        if not self.detener_minado():
            raise ErrorSimulacion("MINERIA_ACTIVA", "No se pudo detener el minado", 409)
        with self._lock:
            self.config.update(
                {
                    "num_nodes": int(num_nodes),
                    "dificultad": int(dificultad),
                    "modo": modo,
                    "semilla": semilla,
                }
            )
            self._construir()
            self._evento("config", "Configuración aplicada", datos=dict(self.config))
            return dict(self.config)

    def reset(self) -> dict[str, Any]:
        if not self.detener_minado():
            raise ErrorSimulacion("MINERIA_ACTIVA", "No se pudo detener el minado", 409)
        with self._lock:
            self._construir()
            self._evento("reset", "Simulación reiniciada")
            return dict(self.config)

    def alterar(self, indice: int, campo: str) -> dict[str, Any]:
        with self._lock:
            if self.mineria.get("activa") or self._pos_activa():
                raise ErrorSimulacion("OCUPADO", "Hay una ronda activa", 409)
            cadena = self.nodos[0].cadena
            if not isinstance(indice, int) or indice < 0 or indice >= len(cadena):
                raise ErrorSimulacion("INDICE_INVALIDO", "Bloque inexistente", 404)
            bloque = cadena[indice]
            if campo == "hash":
                bloque.cabecera.hash = "f" * 64
            elif campo == "hash_anterior":
                bloque.cabecera.hash_anterior = "f" * 64
            elif campo == "merkle_root":
                bloque.cabecera.merkle_root = "f" * 64
            elif campo == "nonce":
                bloque.cabecera.nonce += 1
            elif campo == "monto":
                if not bloque.transacciones:
                    raise ErrorSimulacion("SIN_TRANSACCIONES", "El bloque no tiene transacciones")
                bloque.transacciones[0].monto = float(bloque.transacciones[0].monto) + 1
            else:
                raise ErrorSimulacion("CAMPO_INVALIDO", "Campo no permitido")
            self.cadena_valida = False
            self.motivo_invalidez = f"Alteración de demostración en {campo}"
            self._evento(
                "tamper",
                f"Bloque {indice} alterado en {campo}",
                altura=bloque.cabecera.altura,
                datos={"campo": campo},
            )
            return {
                "valida": False,
                "motivo": self.motivo_invalidez,
                "bloque": bloque.to_dict(),
            }

    # ------------------------------------------------------------------
    # Snapshot
    # ------------------------------------------------------------------
    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            balances = self._balances()
            nodos = []
            for nodo in self.nodos:
                b = balances.get(nodo.direccion, {})
                stats = self.stats_nodos.get(nodo.id, {})
                nodos.append(
                    {
                        "id": nodo.id,
                        "direccion": nodo.direccion,
                        "altura": nodo.altura,
                        "mempool": len(nodo.mempool),
                        "intentos": stats.get("intentos", 0),
                        "ultimo_hash": stats.get("ultimo_hash", ""),
                        "estado": stats.get("estado", "inactivo"),
                        "disponible": round(float(b.get("disponible", 0.0)), 8),
                        "pendiente": round(float(b.get("pendiente", 0.0)), 8),
                        "enviado": round(float(b.get("enviado", 0.0)), 8),
                        "recibido": round(float(b.get("recibido", 0.0)), 8),
                    }
                )
            cadena = self.nodos[0].cadena
            return {
                "ok": True,
                "config": dict(self.config),
                "altura": cadena[-1].cabecera.altura,
                "cadena_valida": self.cadena_valida,
                "motivo_invalidez": self.motivo_invalidez,
                "mempool": len(self.nodos[0].mempool),
                "mineria": dict(self.mineria),
                "poa": dict(self.poa),
                "nodos": nodos,
                "bloques": [
                    b.to_dict() for b in cadena[-MAX_BLOQUES_SNAPSHOT:]
                ],
                "pos": self.pos.snapshot() if self.pos else {
                    "estado": "INACTIVO",
                    "historial": [],
                    "proponente": None,
                    "intento": None,
                    "V": 0,
                    "A": 0,
                    "umbral": False,
                    "resultado": None,
                    "stakes": {},
                    "votos": {},
                    "firmas": {},
                    "pre_hash": None,
                    "certificado": None,
                    "castigados": [],
                    "deshonesto": False,
                    "error": None,
                },
                "eventos": list(self.eventos[-50:]),
            }

    def cadena_json(self) -> dict[str, Any]:
        with self._lock:
            ok, motivo = self._validar_cadena_actual()
            return {
                "ok": True,
                "valida": ok,
                "motivo": motivo,
                "bloques": [b.to_dict() for b in self.nodos[0].cadena],
                "validadores": self._validadores_map(),
                "autoridades": list(self.autoridades)
                if self.config["modo"] == "poa"
                else [],
            }
