# SYSTEM PROMPT / AGENT.md - Proyecto Blockchain Final (Meta: 11/10)

## Contexto
El repositorio ya tiene una base modular (nucleo/, app.py). Debes refactorizarlo para cumplir estrictamente con `guia_simulador_blockchain.pdf` y `rubrica_proyecto_blockchain.pdf`. El objetivo es obtener 10/10 base + 1 punto extra.

## Arquitectura (Obligatoria)
- `app.py`: solo rutas Flask, validación de entradas y JSON.
- `nucleo/cripto.py`: Ed25519 (cryptography), firma, verificación.
- `nucleo/bloque.py`: Transaccion, Bloque, hash_bloque, validar_cadena.
- `nucleo/red.py`: Nodo, difusión simulada en memoria.
- `nucleo/pow.py`: ronda PoW, recompensas pendientes (6 confirmaciones).
- `nucleo/pos.py`: apuestas, sorteo ponderado reproducible, votación 2/3, castigo (slashing).
- N entre 10 y 20, configurable en UI. Rechazar otros valores.
- Semilla de azar configurable para repetibilidad.

## Reglas de Consenso (Críticas)
### PoW
- Nonces disjuntos: nodo i prueba i, i+N, i+2N...
- Competencia visible en UI (fetch 200-500ms).
- Al ganar uno, todos se detienen (threading.Event + Lock).
- Recompensa con 6 confirmaciones: el saldo del ganador no sube hasta altura h+6. UI muestra saldo disponible vs pendiente.
- Regla de desempate: [DEFINIR: gana el ID de nodo más bajo / gana el hash menor].

### PoS
- Máquina de estados visible: APUESTAS → SORTEO → CANDIDATO → VOTACION → ACEPTADO/RECHAZADO.
- Sorteo ponderado por apuesta usando SHA256(hash_anterior | numero | intento).
- Votación: peso = apuesta. Aceptación si 3V >= 2A.
- Castigo: si el proponente es deshonesto, pierde su apuesta (Regla A) o min(apuesta, alfa * valor_tx) (Regla B).

## Robustez (35% de la nota)
La app NUNCA debe lanzar error 500. Maneja con try/except y mensajes claros en UI:
- Transacciones: montos <= 0, no numéricos, emisor==receptor, firmas inválidas, saldo insuficiente, doble gasto.
- Cadena: hashes alterados, hash_anterior incorrecto, cadena más corta.
- PoW: minar mientras ya se mina, timeout, dificultad inalcanzable.
- PoS: apuestas > saldo, cero o negativas, votos en 2/3 exacto, validadores sin saldo, todos castigados.
- App: reinicio en caliente, recarga a mitad de ronda, peticiones directas con JSON malformado.

## Punto Extra (11/10)
### Técnica avanzada (ELEGIR E IMPLEMENTAR UNA)
Investiga y selecciona **una** de las siguientes opciones. La decisión debe justificarse en el reporte final, considerando viabilidad técnica, tiempo de implementación y valor demostrativo.

**Opciones (ordenadas de menor a mayor complejidad):**
1. **Multifirma (Multisig)**: Una transacción requiere M de N firmas para ser válida. Sencilla de integrar con Ed25519.
2. **Compartición de secretos de Shamir**: Dividir una clave privada en fragmentos. Útil para custodia distribuida.
3. **Firma de anillo (Ring Signatures)**: Permite firmar de forma anónima dentro de un grupo. Existe `pyring` con Ed25519.
4. **QR compartido**: Generación de códigos QR para compartir claves o transacciones. Poco "avanzado" criptográficamente, pero útil en UI.
5. **Algoritmo poscuántico**: Implementar un esquema de firma resistente a computación cuántica (ej. basado en retículos). Alta complejidad.
6. **Conocimiento cero (ZKPs)**: Demostrar conocimiento de un valor sin revelarlo. Con `py_ecc` se pueden implementar pruebas educativas (Schnorr, Groth16 simplificado). **Alto valor demostrativo y está bien documentado en la literatura.**

**Recomendación del agente**: Evalúa el estado del repositorio y el tiempo disponible. Si se busca un equilibrio entre impacto y viabilidad, **ZKP con `py_ecc`** (una prueba de conocimiento cero simple) es probablemente la opción con mejor relación esfuerzo/beneficio. Si el equipo prefiere algo más directo, **Multifirma** es la más segura de completar.

### Salvaguarda de clave privada
Las claves privadas de los nodos NO deben estar en texto plano en el código. Usar derivación de contraseña (PBKDF2) o cifrado simétrico (Fernet) para protegerlas.

### Auditoría IA (Obligatoria para el +1)
1. Ejecutar `bandit -r nucleo/ app.py` y `pip-audit`.
2. Utilizar las herramientas de auditoría que el equipo haya investigado (ver sección de research). Opciones sugeridas: `ai-code-review-mcp`, `opencode-power-pack`, o el subagente `python-security-agent`.
3. Generar `AUDITORIA_IA.md` con hallazgos (instrucción usada + respuesta) y correcciones aplicadas o justificación de no aplicación.

## Pruebas y Entregables
- `pytest` cubriendo todos los casos de la sección 5 de la guía.
- `README.md` con instrucciones de instalación limpia.
- UI con bitácora de eventos (bloques, rechazos, castigos, recompensas acreditadas).