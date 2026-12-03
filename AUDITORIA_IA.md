# Auditoría de seguridad y revisión IA

**Fecha:** 2026-12-01
**Alcance:** `app.py` y el paquete `nucleo/`, incluido `nucleo/poa.py`.
**Fuera de alcance:** `templates/`, `static/` y el proyecto legado `blockchain/`.

## 1. Alcance

Se auditaron `app.py` y el paquete `nucleo/` del simulador 3deBlock. El objetivo fue detectar problemas de validación, exposición de datos, concurrencia, criptografía, configuración HTTP, errores de lógica, manejo de excepciones y código muerto o duplicado, y corregir o justificar cada hallazgo.

La interfaz Jinja y el JavaScript no forman parte de esta auditoría formal. La afirmación anterior sobre el escape del JavaScript se retira: se revisará después del rediseño de la interfaz, en una revisión separada.

## 2. Método y herramientas

- `bandit -q -r nucleo app.py`
- `pip-audit -r requirements.txt`
- `pytest -q`
- `pytest -q --cov=nucleo --cov=app --cov-report=term-missing`
- Revisión de seguridad con el agente de IA en modo lectura, con instrucción de revisar rutas Flask, validación, criptografía, PoS/PoW, concurrencia, excepciones y código muerto.
- No había un MCP de auditoría configurado (`ai-code-review-mcp`, `opencode-power-pack` o similar); se documenta esta limitación y se usó el subagente disponible.

## 3. Resultados de las herramientas

| Herramienta | Resultado |
|---|---|
| `bandit` | Sin hallazgos |
| `pip-audit` | Sin vulnerabilidades conocidas en las dependencias fijadas |
| `pytest` | **85 pruebas aprobadas** |
| Cobertura | **76 % global** (app 74 %, bloque 76 %, cripto 86 %, poa 77 %, pos 79 %, pow 67 %, red 75 %, zkp 83 %) |

## 4. Hallazgos y tratamiento

| ID | Hallazgo | Severidad | Estado | Corrección / justificación |
|---|---|---|---|---|
| A1 | El contenido de la declaración se guardaba on-chain y se exponía en `/estado` y `/cadena.json` | Alta | Corregido | La app deriva el hash y guarda solo `tipo_declaracion`, `ejercicio` y `hash_declaracion`; el contenido queda fuera de la cadena y de las respuestas. |
| A2 | CSRF: se aceptaban formularios y el servidor firmaba con la wallet del emisor | Media | Mitigado | Todas las rutas mutables exigen `Content-Type: application/json` y rechazan formularios con 415. Queda como riesgo residual que la demo firma en el servidor; en producción la firma debe hacerse en el cliente. |
| A3 | JSON vacío o malformado aplicaba valores por defecto (incluido iniciar PoS) | Media | Corregido | JSON malformado devuelve 400; `/config` exige `num_nodes`, `dificultad` y `modo`; `/pos_round` exige apuestas y `/pos_vote` exige voto. |
| A4 | Inyección de `datos` crudos y hash de declaración no verificado | Media | Corregido | Se eliminó la inyección de `datos`; el hash se deriva del contenido y un hash de cliente distinto se rechaza. |
| A5 | Las apuestas PoS no bloqueaban el saldo disponible | Media | Corregido | `Simulacion._stakes_bloqueados()` descuenta las apuestas de la ronda abierta al validar transacciones monetarias. |
| A6 | Validación de bloques de pares incompleta | Media | Aceptado | El simulador no tiene red P2P real; `Nodo.recibir_bloque` y `recibir_cadena` validan PoW/PoS, Merkle, firmas y certificado. Una red real requeriría más reglas de fork y peers. |
| A7 | Mempool y `nonces_probados` sin límite | Baja | Aceptado | El cuerpo HTTP está limitado a 1 MB, la simulación es en memoria y `nonces_probados` es una ayuda de pruebas; no hay exposición externa. |
| A8 | El ZKP no estaba ligado al emisor y los escalares no tenían cota | Baja | Corregido | El desafío incluye `emisor`; `parsear_escalar` limita la longitud y valida el rango; la autenticación real sigue siendo la firma Ed25519 de la transacción. |
| A9 | Faltaban cabeceras de seguridad y `TRUSTED_HOSTS` | Baja | Mitigado | Se añadieron `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` y CSP. `TRUSTED_HOSTS` se deja para despliegue porque la demo corre en localhost. |
| A10 | Los errores internos se enmascaraban como 400 | Informativo | Aceptado | Se registra la excepción con `app.logger.exception` y se devuelve un mensaje controlado; no se filtra el stack al cliente. |
| A11 | PoA con una sola firma y tres autoridades fijas | Media-baja | Aceptado | Es una simplificación didáctica. En producción se exige 2/3 de firmas, HSMs, revocación de autoridades y gobernanza; se documenta como riesgo residual. |

## 5. Controles correctos verificados

- Sin ejecución de comandos, SQL, `eval` ni deserialización insegura.
- Jinja escapa por defecto; el JavaScript no forma parte del alcance formal de esta auditoría.
- No hay claves privadas hardcodeadas; las wallets de nodo se derivan con PBKDF2-HMAC-SHA256 (200 000 iteraciones) desde una passphrase de entorno o una aleatoria por ejecución.
- Límite de cuerpo HTTP de 1 MB.
- Bloqueo de estado y parada de hilos de minado; no se observaron deadlocks en las pruebas de concurrencia.
- Firmas Ed25519 verificadas en transacciones y certificados PoS; hashes encadenados y Merkle validados.
- El contenido de las declaraciones no se serializa en la cadena ni en `/estado`.

## 6. Revisión IA: instrucción y respuesta

### 6.1 Revisión original (resumen)

**Instrucción utilizada (resumen):** «Revisa `app.py` y `nucleo/` como auditor de seguridad. Busca exposición de datos, validación insuficiente, CSRF, inyección, problemas de concurrencia, criptografía y configuración HTTP. No modifiques archivos; devuelve hallazgos con severidad y evidencia.»

**Respuesta (resumen):** el subagente confirmó que no había RCE, SQL, `eval`, claves hardcodeadas, XSS evidente ni deadlocks, y señaló A1–A10. Las correcciones A1–A5 y A8–A9 se aplicaron; A6, A7 y A10 se justifican por el alcance de simulador local.

### 6.2 Segunda revisión (transcripción)

Se ejecutó una segunda revisión en modo lectura sobre el código ya corregido, con la instrucción literal registrada a continuación. La respuesta se resume en la tabla siguiente.

**Instrucción literal:**

> Revisa app.py y el paquete nucleo/ como auditor de seguridad. Busca exposición de datos, validación insuficiente, CSRF, inyección, problemas de concurrencia, criptografía, configuración HTTP, errores de lógica, manejo deficiente de excepciones y código muerto o duplicado. No modifiques ningún archivo. Devuelve una tabla de hallazgos con ID, severidad, archivo:línea, evidencia, impacto y recomendación; y una lista de controles correctos verificados.

**Respuesta:**

La segunda revisión confirmó los diez hallazgos y no encontró vulnerabilidades críticas nuevas. El detalle verificado es el siguiente.

| ID | Severidad | Ubicación revisada | Resultado de la segunda revisión |
|---|---|---|---|
| A1 | Alta | `app.py:218-229`; `nucleo/red.py:822` | El contenido no se serializa; solo viajan tipo, ejercicio y hash. |
| A2 | Media | `app.py:56-71`, `277`, `306`, `358` | Todas las rutas mutables exigen JSON; un formulario recibe 415. Persiste la firma en servidor como riesgo residual. |
| A3 | Media | `app.py:289-301`, `323-354` | Faltantes de configuración, apuestas vacías y voto ausente se rechazan con 400. |
| A4 | Media | `app.py:219-224` | Un hash de cliente distinto al derivado se rechaza con `HASH_DECLARACION`. |
| A5 | Media | `nucleo/red.py:294`, `394` | Las apuestas abiertas se descuentan del saldo disponible antes de validar una tx monetaria. |
| A6 | Media | `nucleo/red.py` (`recibir_bloque`, `recibir_cadena`) | La validación local cubre PoW/PoS, Merkle, firmas y certificado; no hay red P2P real. Se acepta como limitación de alcance. |
| A7 | Baja | `app.py:30`; `nucleo/red.py` | El cuerpo HTTP está limitado a 1 MB; mempool y nonces quedan en memoria. Se acepta para el simulador. |
| A8 | Baja | `nucleo/zkp.py:61`, `90-133` | El desafío incluye emisor y los escalares tienen cota; una prueba de otra cuenta no verifica. |
| A9 | Baja | `app.py:35-50` | Cabeceras y CSP presentes; `TRUSTED_HOSTS` y TLS quedan para despliegue. |
| A10 | Informativo | `app.py:482-484` | La excepción se registra y el cliente recibe un mensaje controlado; no se filtra el stack. |

Controles correctos confirmados: no hay RCE, SQL, `eval` ni deserialización insegura; las claves de nodo se derivan con PBKDF2-HMAC-SHA256; las firmas Ed25519 y los hashes encadenados se verifican; el contenido de las declaraciones no aparece en `/estado` ni en `/cadena.json`.

**Veredicto de la segunda revisión:** no quedan hallazgos críticos abiertos. A2 y A9 conservan riesgos residuales de demo local; A6, A7 y A10 se aceptan con la justificación anterior; A11 se acepta como simplificación de PoA. La evidencia ejecutable es la suite de 85 pruebas, `bandit` sin hallazgos y `pip-audit` sin vulnerabilidades conocidas.

## 7. Riesgos residuales

- La demo firma en el servidor para simplificar la experiencia; no sustituye una autenticación real.
- No hay persistencia ni red P2P; reiniciar el proceso reconstruye el estado.
- La CSP permite `'unsafe-inline'` para el script de tema; en producción se movería a un archivo y se eliminaría.
- `TRUSTED_HOSTS` y TLS deben configurarse en un despliegue real.
- `templates/` y `static/` no están cubiertos por esta auditoría; el rediseño de la interfaz debe revisarse aparte.

## 8. Conclusión

La aplicación queda sin hallazgos de `bandit`, sin vulnerabilidades conocidas en dependencias y con las exposiciones críticas corregidas. A6, A7 y A10 se aceptan con justificación; A2 queda mitigado y conserva el riesgo residual de la firma en servidor. Los riesgos propios de un simulador local están documentados.

## 9. Anexo de evidencia

No se dispone de un diff histórico independiente porque las correcciones se consolidaron en el commit `967d727`. La evidencia se presenta como ubicación actual del control y prueba de regresión ejecutable.

| ID | Evidencia de código | Prueba de regresión | Comando |
|---|---|---|---|
| A1 | `app.py:218-229` deriva el hash y solo añade metadatos; `app.py:193-270` no acepta `datos` crudos. | `tests/test_routes.py:192` `test_declaracion_no_expone_contenido` | `pytest -q tests/test_routes.py::test_declaracion_no_expone_contenido` |
| A2 | `app.py:56-71` exige JSON; llamadas en `app.py:277`, `306`, `358`; rutas mutables restantes validan al inicio. | `tests/test_routes.py:244` `test_rutas_mutables_exigen_json` (3 rutas) | `pytest -q tests/test_routes.py::test_rutas_mutables_exigen_json` |
| A3 | `app.py:283-295` campos de configuración; `app.py:317-334` apuestas; `app.py:340-348` voto. | `tests/test_routes.py:251` `test_config_exige_campos`; `tests/test_routes.py:37` JSON malformado | `pytest -q tests/test_routes.py::test_config_exige_campos tests/test_routes.py::test_app02_json_malformado` |
| A4 | `app.py:219-224` compara el hash del cliente con el derivado y rechaza la diferencia. | `tests/test_routes.py:259` `test_declaracion_hash_distinto` | `pytest -q tests/test_routes.py::test_declaracion_hash_distinto` |
| A5 | `nucleo/red.py:294` calcula stakes bloqueados; `nucleo/red.py:394` los descuenta del disponible. | `tests/test_routes.py:218` `test_apuesta_pos_bloquea_saldo` | `pytest -q tests/test_routes.py::test_apuesta_pos_bloquea_saldo` |
| A6 | `nucleo/red.py` `Nodo.recibir_bloque` y `Nodo.recibir_cadena` validan PoW/PoS, Merkle, firmas y certificado. | Cobertura de `tests/test_bloque.py` y `tests/test_red.py`; sin prueba dedicada de fork P2P. | `pytest -q tests/test_bloque.py tests/test_red.py` |
| A7 | `app.py:30` limita el cuerpo a 1 MB. | `tests/test_routes.py:47` `test_app07_body_mayor_a_1mb` | `pytest -q tests/test_routes.py::test_app07_body_mayor_a_1mb` |
| A8 | `nucleo/zkp.py:61` valida escalares; `nucleo/zkp.py:90-102` y `115-133` incluyen emisor en el desafío. | `tests/test_zkp.py:41` `test_mensaje_o_emisor_incorrectos`; `tests/test_routes.py:230` `test_zkp_verify_prueba_manipulada` | `pytest -q tests/test_zkp.py::test_mensaje_o_emisor_incorrectos tests/test_routes.py::test_zkp_verify_prueba_manipulada` |
| A9 | `app.py:35-50` añade cabeceras y CSP. | `tests/test_routes.py:211` `test_cabeceras_de_seguridad` | `pytest -q tests/test_routes.py::test_cabeceras_de_seguridad` |
| A10 | `app.py:482-484` registra la excepción y devuelve un mensaje controlado. | Revisión de código; no se añadió prueba dedicada. | `sed -n '475,477p' app.py` |
| A11 | `nucleo/poa.py` verifica turno, firma y `poa_proof`; la firma única queda documentada. | `tests/test_poa.py` (10 casos) | `pytest -q tests/test_poa.py` |

### 9.1 Comandos globales reproducidos

```bash
pytest -q
pytest -q --cov=nucleo --cov=app --cov-report=term-missing
bandit -q -r nucleo app.py
pip-audit -r requirements.txt
```

Resultados: 85 pruebas aprobadas; cobertura 76 %; `bandit` sin hallazgos; `pip-audit` sin vulnerabilidades conocidas.
