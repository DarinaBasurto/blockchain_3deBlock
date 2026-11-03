# Auditoría de seguridad y revisión IA

## 1. Alcance

Se auditaron `app.py` y el paquete `nucleo/` del simulador 3deBlock. El objetivo fue detectar problemas de validación, exposición de datos, concurrencia, criptografía y configuración HTTP, y corregir o justificar cada hallazgo.

## 2. Método y herramientas

- `bandit -r nucleo/ app.py`
- `pip-audit -r requirements.txt`
- `pytest -q` y `pytest --cov=nucleo --cov=app`
- Revisión de seguridad con un subagente de IA en modo lectura, con instrucción de revisar rutas Flask, validación, criptografía, PoS/PoW y concurrencia.
- No había un MCP de auditoría configurado (`ai-code-review-mcp`, `opencode-power-pack` o similar); se documenta esta limitación y se usó el subagente disponible.

## 3. Resultados de las herramientas

| Herramienta | Resultado |
|---|---|
| `bandit` | Sin hallazgos después de corregir B110 (`try/except/pass` en el callback `on_stats`) |
| `pip-audit` | Sin vulnerabilidades conocidas en las dependencias fijadas |
| `pytest` | 51 pruebas aprobadas |
| Cobertura | ~76 % del núcleo (app 72 %, bloque 75 %, cripto 84 %, pos 79 %, pow 67 %, red 74 %, zkp 84 %) |

## 4. Hallazgos y tratamiento

| ID | Hallazgo | Severidad | Estado | Corrección / justificación |
|---|---|---|---|---|
| A1 | El contenido de la declaración se guardaba on-chain y se exponía en `/estado` y `/cadena.json` | Alta | Corregido | La app deriva el hash y guarda solo `tipo_declaracion`, `ejercicio` y `hash_declaracion`; el contenido queda fuera de la cadena y de las respuestas. |
| A2 | CSRF: se aceptaban formularios y el servidor firmaba con la wallet del emisor | Media | Mitigado | Las rutas mutables exigen `Content-Type: application/json` y rechazan formularios con 415. Sigue siendo una demo local; en producción la firma debe hacerse en el cliente. |
| A3 | JSON vacío o malformado aplicaba valores por defecto (incluido iniciar PoS) | Media | Corregido | JSON malformado devuelve 400; `/config` exige `num_nodes`, `dificultad` y `modo`; `/pos_round` exige apuestas y `/pos_vote` exige voto. |
| A4 | Inyección de `datos` crudos y hash de declaración no verificado | Media | Corregido | Se eliminó la inyección de `datos`; el hash se deriva del contenido y un hash de cliente distinto se rechaza. |
| A5 | Las apuestas PoS no bloqueaban el saldo disponible | Media | Corregido | `Simulacion._stakes_bloqueados()` descuenta las apuestas de la ronda abierta al validar transacciones monetarias. |
| A6 | Validación de bloques de pares incompleta | Media | Aceptado | El simulador no tiene red P2P real; `Nodo.recibir_bloque` y `recibir_cadena` validan PoW/PoS, Merkle, firmas y certificado. Una red real requeriría más reglas de fork y peers. |
| A7 | Mempool y `nonces_probados` sin límite | Baja | Aceptado | El cuerpo HTTP está limitado a 1 MB, la simulación es en memoria y `nonces_probados` es una ayuda de pruebas; no hay exposición externa. |
| A8 | El ZKP no estaba ligado al emisor y los escalares no tenían cota | Baja | Corregido | El desafío incluye `emisor`; `parsear_escalar` limita la longitud y valida el rango; la autenticación real sigue siendo la firma Ed25519 de la transacción. |
| A9 | Faltaban cabeceras de seguridad y `TRUSTED_HOSTS` | Baja | Mitigado | Se añadieron `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` y CSP. `TRUSTED_HOSTS` se deja para despliegue porque la demo corre en localhost. |
| A10 | Los errores internos se enmascaraban como 400 | Informativo | Aceptado | Se registra la excepción con `app.logger.exception` y se devuelve un mensaje controlado; no se filtra el stack al cliente. |

## 5. Controles correctos verificados

- Sin ejecución de comandos, SQL, `eval` ni deserialización insegura.
- Jinja escapa por defecto y el JavaScript usa escape antes de insertar texto.
- No hay claves privadas hardcodeadas; las wallets de nodo se derivan con PBKDF2-HMAC-SHA256 (200 000 iteraciones) desde una passphrase de entorno o una aleatoria por ejecución.
- Límite de cuerpo HTTP de 1 MB.
- Bloqueo de estado y parada de hilos de minado; no se observaron deadlocks en las pruebas de concurrencia.
- Firmas Ed25519 verificadas en transacciones y certificados PoS; hashes encadenados y Merkle validados.

## 6. Revisión IA: instrucción y respuesta

**Instrucción utilizada (resumen):** “Revisa `app.py` y `nucleo/` como auditor de seguridad. Busca exposición de datos, validación insuficiente, CSRF, inyección, problemas de concurrencia, criptografía y configuración HTTP. No modifiques archivos; devuelve hallazgos con severidad y evidencia.”

**Respuesta (resumen):** el subagente confirmó que no había RCE, SQL, `eval`, claves hardcodeadas, XSS evidente ni deadlocks, y señaló A1–A10. Las correcciones A1–A5 y A8–A9 se aplicaron; A6, A7 y A10 se justifican por el alcance de simulador local.

## 7. Riesgos residuales

- La demo firma en el servidor para simplificar la experiencia; no sustituye una autenticación real.
- No hay persistencia ni red P2P; reiniciar el proceso reconstruye el estado.
- La CSP permite `'unsafe-inline'` para el script de tema; en producción se movería a un archivo y se eliminaría.
- `TRUSTED_HOSTS` y TLS deben configurarse en un despliegue real.

## 8. Conclusión

La aplicación queda sin hallazgos de `bandit`, sin vulnerabilidades conocidas en dependencias y con las exposiciones críticas corregidas. Los riesgos residuales son propios de un simulador local y están documentados.
