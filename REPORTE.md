# Reporte del proyecto — 3deBlock

## 1. Objetivo

Simulador didáctico de una blockchain con consenso PoW, PoS y PoA, interfaz web configurable, bitácora de eventos, validación criptográfica y una técnica avanzada de privacidad. El caso de uso es **ManifestaNet**: la cadena conserva el hash y los metadatos mínimos de una declaración; el contenido y los datos personales permanecen fuera de la cadena.

## 2. Arquitectura

| Capa | Archivo | Responsabilidad |
|---|---|---|
| Rutas | `app.py` | Flask, validación de entrada, JSON, cabeceras y errores |
| Cripto | `nucleo/cripto.py` | JSON canónico, SHA-256, Ed25519, PBKDF2 |
| Bloques | `nucleo/bloque.py` | Transacción, cabecera, bloque, Merkle, validación de cadena |
| Red | `nucleo/red.py` | Nodo, red en memoria, estado de la simulación |
| PoW | `nucleo/pow.py` | Carrera de nonces, parada global, recompensas y madurez |
| PoS | `nucleo/pos.py` | Apuestas, sorteo, votación 2/3, certificado y slashing |
| PoA | `nucleo/poa.py` | Tres autoridades, turno rotatorio, firma Ed25519 y validación |
| ZKP | `nucleo/zkp.py` | Schnorr con Fiat–Shamir sobre secp256k1 |
| UI | `templates/`, `static/` | Tailwind + DaisyUI + JavaScript vanilla |

La lógica de consenso no depende de Flask. `app.py` solo traduce HTTP a operaciones de `Simulacion` y devuelve JSON o HTML.

## 3. Reglas implementadas

### PoW
- N nodos entre 10 y 20, configurable.
- Nonces disjuntos: el nodo `i` prueba `i, i+N, i+2N...`.
- Todos compiten; al primer bloque válido se activa `stop_event` y se detiene el resto.
- Desempate: gana el hash lexicográficamente menor.
- Recompensa explícita de 50 en la cabecera; no se puede falsificar.
- Madurez de 6 confirmaciones: el saldo se muestra como disponible o pendiente.

### PoS
- Estados visibles: `APUESTAS → SORTEO → CANDIDATO → VOTACION → ACEPTADO/RECHAZADO`.
- Sorteo ponderado reproducible: `SHA256(semilla | hash_anterior | número | intento)`.
- Peso del voto = apuesta; aceptación si `3V >= 2A`.
- El bloque lleva un certificado `pos_proof` con proponente, stakes, votos, `V`, `A` y firmas Ed25519.
- `validar_cadena` verifica el certificado sin confiar en estado en memoria.
- Proponente deshonesto: Regla A (pierde toda la apuesta). La Regla B queda disponible como parámetro de pruebas.
- Si no quedan validadores activos con stake, la ronda termina en `SUSPENDIDO`.

### Transacciones
- `moneda`: monto finito y mayor que 0; emisor distinto del receptor.
- `declaracion`: monto 0, receptor `REGISTRO`, tipo, ejercicio y hash de 64 hex.
- La app deriva el hash del contenido y **no guarda el contenido** en la cadena.
- Firmas Ed25519; `tx_id` determinista sobre JSON canónico.
- Doble gasto, saldo insuficiente, declaración inicial duplicada y firmas inválidas se rechazan con códigos claros.

## 4. Punto extra: ZKP Schnorr

Se eligió **Schnorr con Fiat–Shamir sobre secp256k1** porque:

- Es verificable, compacto y didáctico.
- `py_ecc` 8.0.0 lo soporta en Python 3.14.
- Se integra con la declaración: la prueba demuestra conocimiento de un secreto sin revelarlo.
- El desafío incluye dominio, generador, `Y`, `R`, `message_hash` y **emisor**, lo que evita reutilizar una prueba entre cuentas.
- La transacción sigue autenticada con Ed25519; el ZKP es una prueba adicional de privacidad, no un reemplazo de la firma.

La prueba se puede incluir en `data["zkp"]`; el nodo la verifica antes de aceptar la transacción. Una prueba manipulada, un mensaje distinto o un emisor distinto se rechazan.

## 5. Interfaz

- Dashboard con métricas, carrera PoW por nodo, últimos bloques y bitácora.
- Red: tarjetas/tabla con intentos, hash, estado, altura, mempool, saldo disponible y pendiente.
- PoS: stepper, apuestas, proponente, votos, umbral, certificado y slashing.
- PoA: pestaña propia, tres autoridades, turno, firma y `poa_proof`.
- Cadena: timeline, detalle y demostración de alteración.
- ZKP: generación, verificación y manipulación.
- Bitácora filtrable con bloques, rechazos, castigos y recompensas.
- Tema institucional claro/oscuro, responsive, `aria-live`, foco visible y `prefers-reduced-motion`.

## 6. Pruebas y auditoría

- 85 pruebas con `pytest`, incluyendo concurrencia, timeout, doble gasto, certificado PoS, PoA y ZKP.
- Cobertura global: 76 % (puede variar al añadir pruebas).
- `bandit`: sin hallazgos.
- `pip-audit`: sin vulnerabilidades conocidas.
- Revisión de seguridad con subagente de IA; hallazgos y correcciones en `AUDITORIA_IA.md`.

## 7. Demostración sugerida

1. Abrir la app y aplicar N=10, dificultad 3, modo PoW.
2. Enviar una transacción monetaria y minar; observar la carrera y el saldo pendiente.
3. Minar seis bloques más y ver la recompensa acreditada.
4. Cambiar a PoS, repartir apuestas, sortear, votar y revisar el certificado.
5. Activar “proponente deshonesto” y ver el slashing.
6. Alterar un bloque y comprobar que la cadena queda inválida.
7. Generar una prueba ZKP, verificarla y manipularla para ver el rechazo.

## 8. Límites y decisiones

- Es un simulador local, no una red P2P real.
- No implementa JWT, SAP, intranet ni plazos legales de ManifestaNet.
- La CSP usa `'unsafe-inline'` para el script de tema; en producción se movería a un archivo y se eliminaría.
- El servidor firma con la wallet del emisor para facilitar la demo; en producción la firma debe ocurrir en el cliente.
- No hay persistencia en disco: reiniciar el proceso reconstruye la simulación.
