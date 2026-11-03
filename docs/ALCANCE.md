# Alcance: simulador 3deBlock y ManifestaNet

## Qué es este repositorio

Un simulador didáctico de blockchain con consenso PoW y PoS, API Flask, interfaz web y pruebas automatizadas. El objetivo es demostrar los mecanismos de consenso, la integridad de la cadena y la robustez de la aplicación.

## Relación con ManifestaNet

ManifestaNet es el caso de uso de negocio que inspiró el proyecto. Sus documentos describen un sistema de declaraciones patrimoniales con trámites, plazos, módulos de intereses y autenticación. **No forman parte del alcance del simulador** y no se implementan en este repositorio.

En el simulador, una declaración se representa así:

| Elemento | Dónde vive |
|---|---|
| Hash de la declaración | On-chain, dentro de la transacción |
| Tipo, ejercicio y contenido resumido | On-chain |
| Documento original y datos personales | Off-chain, fuera del simulador |
| Firma del declarante | Ed25519 en la transacción |
| Prueba ZKP opcional | On-chain, dentro de `datos["zkp"]` |
| Plazos, JWT, SAP, intranet y tablas de intereses | Fuera de alcance |

La regla de negocio implementada es intencionalmente mínima: una declaración inicial por emisor y ejercicio. No se modelan prórrogas, extemporaneidad, conclusión ni módulos de conflicto de interés.

## Límites explícitos

- No es un sistema productivo ni custodia documentos reales.
- No implementa autenticación de usuarios ni gestión de identidad.
- No sustituye la revisión legal de ManifestaNet.
- Las claves se derivan con una passphrase de demostración; no se usan HSM ni KMS.
- La red es simulada en memoria, sin sockets ni consenso distribuido real.

## Documentos de referencia

Los documentos originales de ManifestaNet se conservan en `docs/manifestanet/` como contexto histórico y de dominio. Cualquier decisión de producto debe validarse contra el alcance de este simulador y no asumir que el sistema completo está implementado.
