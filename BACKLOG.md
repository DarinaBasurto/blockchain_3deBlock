# Backlog de implementación

Fuente de verdad: `/home/sayi/.opencode/plan/PLAN_MAESTRO_BLOCKCHAIN.md`.

## Fase 0 — Andamiaje
- [x] Crear `.venv` e instalar dependencias.
- [x] Verificar API de `py_ecc` 8.0.0.
- [x] Crear estructura de directorios.
- [x] Mover docs de ManifestaNet a `docs/manifestanet/`.
- [x] Crear `BACKLOG.md`, `.gitignore`, `requirements*.txt`, `pytest.ini`.
- [x] Inicializar git en la raíz.

## Fase 1 — Cripto, bloques y red
- [x] `nucleo/cripto.py`.
- [x] `nucleo/bloque.py`.
- [x] `nucleo/red.py` (Nodo/Red/Simulacion).
- [x] Tests de cripto, transacción, bloque y red.

## Fase 2 — PoW
- [x] `nucleo/pow.py` (ronda, recompensa, madurez).
- [x] Tests PoW: nonces disjuntos, parada, desempate, recompensa, madurez y timeout.

## Fase 3 — PoS
- [x] `nucleo/pos.py` (ronda, sorteo, certificado, slashing).
- [x] Tests PoS: apuestas, sorteo reproducible, 2/3, votos, castigo, suspensión y certificado.

## Fase 4 — API y UI
- [x] `app.py` con rutas y validación.
- [x] `Simulacion` integrada.
- [x] UI Tailwind + DaisyUI + JS vanilla.
- [x] Tests de rutas y robustez.

## Fase 5 — Suite Sección 5
- [x] Completar los 25 casos.
- [x] Eliminar `xfail` y placeholders.
- [x] Suite completa: 85 tests pasando.

## Fase 6 — ZKP y claves
- [x] `nucleo/zkp.py`.
- [x] Integración ZKP on-chain opcional.
- [x] PBKDF2 para claves.
- [x] Tests ZKP.

## Fase 7 — Auditoría y documentación
- [x] `bandit` sin hallazgos.
- [x] `pip-audit` sin vulnerabilidades conocidas.
- [x] Corrección de B110 (logging en callback `on_stats`).
- [x] `README.md`, `REPORTE.md`, `AUDITORIA_IA.md`, `docs/*`.
- [x] Git commit final.
- [x] Endurecimiento: JSON-only, sin `contenido` on-chain, stakes PoS bloqueados y cabeceras de seguridad.

## Registro de cambios
- 2026-11-03: creado el backlog; movidos los docs de ManifestaNet; estructura inicial.
- 2026-11-03: núcleo, API y UI implementados.
- 2026-11-03: suite de 51 tests en verde; cobertura total 76%.
- 2026-12-01: 75 tests en verde; evidencia de auditoría y pruebas de rutas mutables añadidas.
- 2026-12-01: PoA con tres autoridades y firma única; 85 tests en verde.
- 2026-11-03: auditoría estática, pip-audit y corrección de B110.
- 2026-11-03: documentación final.
- 2026-11-03: commit inicial en `main` con 45 archivos; 51 tests en verde.
