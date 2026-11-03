# CONTEXT_INDEX.md - Índice y Reglas de Navegación

Contexto vivo de **ManifestaNet** (FiscaNet / Concilianet). Archivos estáticos (consulta) y dinámicos (ejecución/skills).

## Estado vigente (02/11/2026)
- **Alcance de código:** las 6 tablas del Módulo de Intereses (`BusinessClients`, `ParticipationInstitutions`, `FinancialAssistances`, `Trusts`, `Representations`, `StockholdingCompanies`) y sus 6 pantallas en `DEMO - Manifiesta/`.
- **Fuentes:** DDL del ER V2 para columnas y tipos; catálogos de la demo para los ENUM. Ver `DB_SCHEMA.md`.
- **Estado:** integración de `modules/` completa en la rama local `feature/modulo-intereses` (worktree `feature-modulos`), sin tocar `develop`. Ver `REVIEW_MODULES.md` §5.

## Orden de lectura y precedencia
1. **`CONTEXT_INDEX.md`** (este archivo): qué leer.
2. **`PROJECT_CONTEXT.md`**: el qué y el para qué del negocio.
3. **`BUSINESS_RULES.md`**: reglas de negocio.
4. **`AGENTS.md`**: reglas técnicas y de arquitectura.
5. **`DB_SCHEMA.md`**: diccionario de datos vigente (tablas + ENUM).
6. **`CHANGELOG.md`**: historial y "olas de regreso".
7. **`PRACTICUM.md`**: justificación académica (solo entregas universitarias).
8. **`ASSETS.md`**: inventario de archivos y rutas.
9. **`OPEN_ITEMS.md`**: pendientes y bloqueos.
10. **`REVIEW_MODULES.md`**: evaluación de la carpeta `modules/` del compañero.

## Skills (archivos de ejecución)
- **`SKILL_ZEETECH_STANDARDS.md`**: reglas de codificación (backend/frontend).
- **`SKILL_UPDATE_CONTEXT.md`**: protocolo para procesar cambios nuevos.

## Diferenciación de alcance
- **Código:** solo las 6 tablas del Módulo de Intereses. Auth/JWT, SAP, intranet y pasos 1-12 quedan fuera.
- **Documentación:** los 18 pasos para el Practicum; la numeración por pasos se conserva solo en `PRACTICUM.md`.
