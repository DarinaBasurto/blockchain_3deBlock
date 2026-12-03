"""Rutas Flask del simulador 3deBlock.

Toda la lógica de consenso vive en `nucleo/`. Este módulo solo valida entradas,
traduce errores a JSON y sirve la interfaz.
"""

from __future__ import annotations

import math
import os
import secrets
from typing import Any

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from nucleo.bloque import (
    ErrorBloque,
    REGISTRO,
    Transaccion,
)
from nucleo.cripto import ErrorCripto, canonical_json, hash_declaracion, sha256_hex
from nucleo.red import ErrorSimulacion, Simulacion
from nucleo.zkp import ErrorZKP, generar_prueba, hash_mensaje, verificar_prueba
from repaso import LETRAS, REPASO


app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
app.config["JSON_SORT_KEYS"] = False
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024

SIM = Simulacion()


@app.context_processor
def _contexto_repaso():
    """Expone los cuestionarios de repaso a todas las plantillas."""
    return {"repaso": REPASO, "letras": LETRAS}


@app.after_request
def _cabeceras_seguridad(respuesta):
    respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
    respuesta.headers.setdefault("X-Frame-Options", "DENY")
    respuesta.headers.setdefault("Referrer-Policy", "no-referrer")
    respuesta.headers.setdefault(
        "Permissions-Policy", "geolocation=(), microphone=(), camera=()"
    )
    respuesta.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "font-src 'self'; connect-src 'self'; base-uri 'self'; "
        "form-action 'self'; frame-ancestors 'none'",
    )
    return respuesta


# ---------------------------------------------------------------------------
# Helpers de entrada
# ---------------------------------------------------------------------------
def _datos_entrada() -> dict[str, Any]:
    """Exige JSON en las rutas mutables y rechaza cuerpos malformados.

    Exigir `application/json` evita CSRF por formularios simples: un sitio
    externo no puede enviar este Content-Type sin superar el preflight CORS.
    """
    if not request.is_json:
        raise ErrorSimulacion(
            "CONTENT_TYPE",
            "Esta operación requiere Content-Type: application/json",
            415,
        )
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        raise ErrorSimulacion("JSON_INVALIDO", "El cuerpo JSON es inválido", 400)
    return datos


def _texto(datos: dict[str, Any], clave: str, defecto: str = "") -> str:
    valor = datos.get(clave, defecto)
    if valor is None:
        return defecto
    if not isinstance(valor, str):
        raise ErrorSimulacion("ENTRADA_INVALIDA", f"{clave} debe ser texto")
    return valor.strip()


def _numero(datos: dict[str, Any], clave: str, defecto: float | None = None) -> float:
    valor = datos.get(clave, defecto)
    if isinstance(valor, bool) or valor is None:
        raise ErrorSimulacion("ENTRADA_INVALIDA", f"{clave} debe ser numérico")
    try:
        numero = float(valor)
    except (TypeError, ValueError) as exc:
        raise ErrorSimulacion("ENTRADA_INVALIDA", f"{clave} debe ser numérico") from exc
    if not math.isfinite(numero):
        raise ErrorSimulacion("ENTRADA_INVALIDA", f"{clave} debe ser finito")
    return numero


def _entero(datos: dict[str, Any], clave: str, defecto: int | None = None) -> int:
    valor = datos.get(clave, defecto)
    if isinstance(valor, bool) or valor is None:
        raise ErrorSimulacion("ENTRADA_INVALIDA", f"{clave} debe ser entero")
    if isinstance(valor, int):
        return valor
    if isinstance(valor, float) and valor.is_integer():
        return int(valor)
    if isinstance(valor, str):
        try:
            return int(valor.strip(), 10)
        except ValueError as exc:
            raise ErrorSimulacion("ENTRADA_INVALIDA", f"{clave} debe ser entero") from exc
    raise ErrorSimulacion("ENTRADA_INVALIDA", f"{clave} debe ser entero")


def _booleano(datos: dict[str, Any], clave: str, defecto: bool = False) -> bool:
    valor = datos.get(clave, defecto)
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, str):
        return valor.strip().lower() in {"1", "true", "si", "sí", "yes", "on"}
    return bool(valor)


def _ok(payload: dict[str, Any], status: int = 200):
    return jsonify({"ok": True, **payload}), status


def _error(codigo: str, mensaje: str, status: int = 400):
    return jsonify({"ok": False, "codigo": codigo, "mensaje": mensaje}), status


def _hash_declaracion_manifesta(
    contenido: str, tipo: str, ejercicio: int, emisor: str
) -> str:
    return hash_declaracion(
        {
            "contenido": contenido,
            "tipo_declaracion": tipo,
            "ejercicio": ejercicio,
            "emisor": emisor,
            "dominio": "ManifestaNet",
        }
    )


# ---------------------------------------------------------------------------
# Páginas
# ---------------------------------------------------------------------------
@app.get("/")
def dashboard():
    return render_template("dashboard.html", config=SIM.config)


@app.get("/red")
def red():
    return render_template("red.html", config=SIM.config)


@app.get("/pos")
def pos():
    return render_template("pos.html", config=SIM.config)


@app.get("/cadena")
def cadena():
    return render_template("cadena.html", config=SIM.config)


@app.get("/zkp")
def zkp():
    return render_template("zkp.html", config=SIM.config)


@app.get("/bitacora")
def bitacora():
    return render_template("bitacora.html", config=SIM.config)


# ---------------------------------------------------------------------------
# Estado
# ---------------------------------------------------------------------------
@app.get("/estado")
def estado():
    return _ok(SIM.snapshot())


@app.get("/cadena.json")
def cadena_json():
    return _ok(SIM.cadena_json())


# ---------------------------------------------------------------------------
# Transacciones
# ---------------------------------------------------------------------------
@app.post("/transaccion")
def transaccion():
    datos = _datos_entrada()
    proposito = _texto(datos, "proposito", "moneda") or "moneda"
    if proposito not in {"moneda", "declaracion"}:
        raise ErrorSimulacion("TX_INVALIDA", "Propósito inválido")

    emisor_ref = _texto(datos, "emisor")
    wallet = SIM.wallet_de(emisor_ref)
    if wallet is None:
        raise ErrorSimulacion("EMISOR_DESCONOCIDO", "Emisor desconocido")
    emisor = wallet.direccion

    monto = _numero(datos, "monto", 0.0)
    if proposito == "moneda":
        receptor_ref = _texto(datos, "receptor")
        receptor_wallet = SIM.wallet_de(receptor_ref)
        receptor = receptor_wallet.direccion if receptor_wallet else receptor_ref
        if not receptor:
            raise ErrorSimulacion("TX_INVALIDA", "Receptor inválido")
        datos_tx: dict[str, Any] = {}
    else:
        receptor = REGISTRO
        tipo = _texto(datos, "tipo_declaracion", "inicial") or "inicial"
        ejercicio = _entero(datos, "ejercicio", 2026)
        contenido = _texto(datos, "contenido")
        hash_dec = _hash_declaracion_manifesta(contenido, tipo, ejercicio, emisor)
        hash_cliente = _texto(datos, "hash_declaracion")
        if hash_cliente and hash_cliente != hash_dec:
            raise ErrorSimulacion(
                "HASH_DECLARACION",
                "El hash declarado no coincide con el contenido enviado",
            )
        datos_tx = {
            "tipo_declaracion": tipo,
            "ejercicio": ejercicio,
            "hash_declaracion": hash_dec,
        }
        zkp_raw = datos.get("zkp")
        if isinstance(zkp_raw, str) and zkp_raw.strip():
            try:
                import json

                zkp_obj = json.loads(zkp_raw)
            except (TypeError, ValueError) as exc:
                raise ErrorSimulacion("ZKP_INVALIDA", "El campo zkp no es JSON válido") from exc
            if not isinstance(zkp_obj, dict):
                raise ErrorSimulacion("ZKP_INVALIDA", "El campo zkp debe ser un objeto")
            datos_tx["zkp"] = zkp_obj
        elif isinstance(zkp_raw, dict):
            datos_tx["zkp"] = zkp_raw

    tx = Transaccion(
        emisor=emisor,
        receptor=receptor,
        monto=monto,
        proposito=proposito,
        datos=datos_tx,
    )
    firma = datos.get("firma")
    if isinstance(firma, str) and firma.strip():
        tx.firma = firma.strip()
    else:
        tx.firmar(wallet)

    ok, codigo, motivo = SIM.agregar_transaccion(tx)
    if not ok:
        conflicto = codigo in {
            "DOBLE_GASTO",
            "SALDO_INSUFICIENTE",
            "DECLARACION_DUPLICADA",
            "DUPLICADO",
        }
        return _error(
            codigo or "TX_INVALIDA",
            motivo or "Transacción rechazada",
            409 if conflicto else 400,
        )
    return _ok({"tx": tx.to_dict(), "mensaje": "Transacción aceptada"})


# ---------------------------------------------------------------------------
# PoW
# ---------------------------------------------------------------------------
@app.post("/minar")
def minar():
    _datos_entrada()
    return _ok(SIM.iniciar_minado())


@app.post("/poa_block")
def poa_block():
    _datos_entrada()
    return _ok(SIM.proponer_bloque_poa())


@app.post("/config")
def config():
    datos = _datos_entrada()
    faltantes = [campo for campo in ("num_nodes", "dificultad", "modo") if campo not in datos]
    if faltantes:
        raise ErrorSimulacion(
            "ENTRADA_INVALIDA",
            f"Faltan campos de configuración: {', '.join(faltantes)}",
        )
    num_nodes = _entero(datos, "num_nodes")
    dificultad = _entero(datos, "dificultad")
    modo = _texto(datos, "modo") or "pow"
    semilla = _texto(datos, "semilla", "")
    nuevo = SIM.configurar(num_nodes, dificultad, modo, semilla)
    return _ok({"config": nuevo, "mensaje": "Configuración aplicada"})


@app.post("/reset")
def reset():
    _datos_entrada()
    return _ok({"config": SIM.reset(), "mensaje": "Simulación reiniciada"})


@app.post("/alterar")
def alterar():
    datos = _datos_entrada()
    indice = _entero(datos, "indice", -1)
    campo = _texto(datos, "campo", "hash") or "hash"
    return _ok(SIM.alterar(indice, campo))


# ---------------------------------------------------------------------------
# PoS
# ---------------------------------------------------------------------------
@app.post("/pos_round")
def pos_round():
    datos = _datos_entrada()
    apuestas_raw = datos.get("apuestas")
    apuestas: dict[str, float] = {}
    if isinstance(apuestas_raw, dict):
        for vid, monto in apuestas_raw.items():
            apuestas[str(vid)] = _numero({vid: monto}, vid)
    else:
        for key, valor in datos.items():
            if key.startswith("stake_"):
                vid = key[6:]
                if str(valor).strip():
                    apuestas[vid] = _numero({key: valor}, key)
    if not apuestas:
        raise ErrorSimulacion(
            "ENTRADA_INVALIDA",
            "Debes indicar al menos una apuesta para iniciar la ronda PoS",
        )
    deshonesto = _booleano(datos, "deshonesto", False)
    return _ok(SIM.iniciar_pos(apuestas, deshonesto=deshonesto))


@app.post("/pos_vote")
def pos_vote():
    datos = _datos_entrada()
    if "voto" not in datos:
        raise ErrorSimulacion("ENTRADA_INVALIDA", "Falta el campo voto")
    validador = _texto(datos, "validador", "todos") or "todos"
    voto = _texto(datos, "voto")
    if voto not in {"si", "no"}:
        raise ErrorSimulacion("ENTRADA_INVALIDA", "El voto debe ser 'si' o 'no'")
    return _ok(SIM.votar_pos(validador, voto))


@app.post("/pos_finalize")
def pos_finalize():
    _datos_entrada()
    return _ok(SIM.finalizar_pos())


# ---------------------------------------------------------------------------
# ZKP
# ---------------------------------------------------------------------------
@app.post("/zkp/prove")
def zkp_prove():
    datos = _datos_entrada()
    secreto = datos.get("secreto")
    if secreto is None:
        raise ErrorSimulacion("ZKP_INVALIDA", "Falta el secreto")
    emisor_ref = _texto(datos, "emisor")
    wallet = SIM.wallet_de(emisor_ref)
    if wallet is None:
        raise ErrorSimulacion("EMISOR_DESCONOCIDO", "Emisor desconocido")
    emisor = wallet.direccion

    message_hash = _texto(datos, "message_hash")
    if not message_hash:
        contenido = _texto(datos, "contenido")
        if contenido:
            tipo = _texto(datos, "tipo_declaracion", "inicial") or "inicial"
            ejercicio = _entero(datos, "ejercicio", 2026)
            message_hash = _hash_declaracion_manifesta(contenido, tipo, ejercicio, emisor)
        else:
            mensaje = datos.get("mensaje", "")
            message_hash = hash_mensaje(mensaje)
    prueba = generar_prueba(secreto, message_hash, emisor)
    return _ok(
        {
            "prueba": prueba,
            "message_hash": message_hash,
            "emisor": emisor,
            "mensaje": "Prueba generada. El secreto no se devuelve.",
        }
    )


@app.post("/zkp/verify")
def zkp_verify():
    datos = _datos_entrada()
    prueba = datos.get("prueba")
    if isinstance(prueba, str):
        import json

        try:
            prueba = json.loads(prueba)
        except ValueError as exc:
            raise ErrorSimulacion("ZKP_INVALIDA", "La prueba no es JSON válido") from exc
    if not isinstance(prueba, dict):
        raise ErrorSimulacion("ZKP_INVALIDA", "Falta la prueba")
    emisor_ref = _texto(datos, "emisor")
    wallet = SIM.wallet_de(emisor_ref)
    emisor = wallet.direccion if wallet else emisor_ref
    message_hash = _texto(datos, "message_hash") or None
    ok, motivo = verificar_prueba(prueba, emisor, message_hash)
    if not ok:
        return _error("ZKP_INVALIDA", motivo or "Prueba inválida", 400)
    return _ok({"valida": True, "mensaje": "La prueba verifica sin revelar el secreto"})


@app.post("/zkp/hash")
def zkp_hash():
    datos = _datos_entrada()
    contenido = _texto(datos, "contenido")
    emisor_ref = _texto(datos, "emisor")
    wallet = SIM.wallet_de(emisor_ref)
    if wallet is None:
        raise ErrorSimulacion("EMISOR_DESCONOCIDO", "Emisor desconocido")
    tipo = _texto(datos, "tipo_declaracion", "inicial") or "inicial"
    ejercicio = _entero(datos, "ejercicio", 2026)
    return _ok(
        {
            "hash": _hash_declaracion_manifesta(
                contenido, tipo, ejercicio, wallet.direccion
            )
        }
    )


# ---------------------------------------------------------------------------
# Errores
# ---------------------------------------------------------------------------
@app.errorhandler(ErrorSimulacion)
def _handle_simulacion(exc: ErrorSimulacion):
    return _error(exc.codigo, exc.mensaje, exc.http)


@app.errorhandler(ValueError)
def _handle_validacion(exc: ValueError):
    return _error("ENTRADA_INVALIDA", str(exc), 400)


RUTAS_API = frozenset(
    {
        "/estado",
        "/cadena.json",
        "/transaccion",
        "/minar",
        "/poa_block",
        "/config",
        "/reset",
        "/alterar",
        "/pos_round",
        "/pos_vote",
        "/pos_finalize",
        "/zkp/prove",
        "/zkp/verify",
        "/zkp/hash",
    }
)


@app.errorhandler(HTTPException)
def _handle_http(exc: HTTPException):
    if request.path in RUTAS_API:
        return _error("HTTP_ERROR", exc.description or "Error HTTP", exc.code or 400)
    return render_template("error.html", codigo=exc.code, mensaje=exc.description), exc.code


@app.errorhandler(Exception)
def _handle_generico(exc: Exception):
    app.logger.exception("Error controlado: %s", exc)
    return _error("ERROR_CONTROLADO", "La operación no pudo completarse; revisa los datos.", 400)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False, threaded=True)
