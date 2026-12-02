---
title: "Guía de ejecución de la demo web"
subtitle: "3deBlock / ManifestaNet: orden exacto, valores y resultados esperados"
author:
  - "Isaiah Rivas Cabral"
  - "Darina Basurto Palma de la Rosa"
institution: "Universidad Anáhuac"
campus: "Campus Norte"
course: "Blockchain"
advisor: "José de Jesús Ángel Ángel"
date: "02/12/2026"
carrera: "Ingeniería en Sistemas y Tecnologías de la Información"
lang: es
---

# Propósito {-}

Esta guía no es una presentación. Es un **manual de operación** para ejecutar la demo web en el orden correcto, con los valores concretos y el resultado que debe verse en cada paso. Está pensada para que otra persona pueda abrir el proyecto, recorrer las seis vistas y demostrar PoW, PoS, PoA, ZKP, cadena y bitácora sin improvisar.

La idea central es una sola: ManifestaNet conserva en la cadena el hash y los metadatos de una declaración, mientras el documento y los datos personales permanecen fuera. PoW y PoS se muestran como mecanismos didácticos de comparación; PoA se presenta como la modalidad coherente con una red permissionada de órganos de control.

# Antes de empezar

## Arranque

```bash
cd /home/sayi/projects/blockchain_3deBlock
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Se abre `http://127.0.0.1:5000`. Si el puerto está ocupado:

```bash
PORT=5001 python app.py
```

En ese caso, la URL de la demo es `http://127.0.0.1:5001`.

## Preparación de la ventana

Se recomienda usar Chrome o Chromium con la ventana maximizada, zoom al 100 % y el tema claro. Conviene cerrar pestañas y notificaciones. La barra lateral debe verse completa y permanecer fija al hacer scroll.

## Advertencia importante

Cambiar de modo en **Configurar** reinicia la cadena, el mempool y las rondas activas. Los cambios de PoW a PoS y de PoS a PoA son intencionales: cada modalidad empieza con una cadena limpia. Antes de cambiar de modo, se debe avisar que el reinicio es parte de la demostración.

# Mapa de navegación

| Paso | Ruta | Elemento principal |
| :--- | :--- | :--- |
| 01 | `/` | Vista general, configuración, transacción y minado |
| 02 | `/red` | Nodos, saldos, carrera PoW y regla de conflicto |
| 03 | `/pos` | Pestañas PoS y PoA, autoridades, votos y certificados |
| 04 | `/cadena` | Bloques, Merkle, prueba de consenso y alteración |
| 05 | `/zkp` | Generación, verificación y manipulación de la prueba |
| 06 | `/bitacora` | Eventos y filtros |

La barra lateral usa los nombres **Vista general**, **Red y nodos**, **Consensos**, **Cadena**, **Prueba ZKP** y **Bitácora**. El botón **Configurar** está siempre en la esquina superior derecha.

# Orden recomendado

| Fase | Tiempo aproximado | Qué se demuestra |
| :--- | :--- | :--- |
| 1. Configuración y transacción | 3 min | Preparación, firma Ed25519 y mempool |
| 2. PoW | 3 min | Carrera de nonces, ganador y recompensa pendiente |
| 3. PoS | 4 min | Apuestas, sorteo, voto 2/3, certificado y slashing |
| 4. PoA | 4 min | Tres autoridades, turno, firma y `poa_proof` |
| 5. ZKP | 3 min | Prueba de conocimiento cero, verificación y manipulación |
| 6. Cadena y bitácora | 3 min | Merkle, alteración, validez y trazabilidad |
| 7. Auditoría | 2 min | Hallazgos, correcciones y pruebas |

La demo completa toma alrededor de **20 minutos**. Si se dispone de menos tiempo, el recorrido mínimo es: configuración, PoA con tres bloques, ZKP y auditoría.

# Paso 1. Configuración inicial

1. Abrir `/` y comprobar que la barra lateral muestra **Paso 01 / 06**.
2. Hacer clic en **Configurar**.
3. Introducir:
   - Número de nodos: `10`.
   - Dificultad PoW: `3`.
   - Consenso: `PoW — prueba de trabajo`.
   - Semilla: `demo-2026`.
4. Hacer clic en **Aplicar configuración**.

**Resultado esperado:** el Dashboard muestra altura `0`, nodos `10`, mempool `0`, consenso `POW` e integridad `válida`. La cadena contiene solo el génesis.

**Qué explicar:** la configuración reinicia el estado. El génesis tiene dificultad 0 y no tiene transacciones. Los saldos iniciales de simulación son N0 = 500, N1 = 200 y N2 = 200.

# Paso 2. Enviar una transacción

1. En el Dashboard, localizar el panel **Enviar una transacción**.
2. Mantener **Propósito: Moneda**.
3. Introducir monto `10`.
4. Elegir emisor `N0` y receptor `N1`.
5. Hacer clic en **Enviar transacción**.

**Resultado esperado:** aparece un aviso de éxito; el campo **Mempool** aumenta a `1`. La transacción queda pendiente, todavía no está en un bloque.

**Qué explicar:** la operación se firma con Ed25519 y se difunde a la mempool. El servidor firma en esta demo; en producción la firma debe ocurrir en el cliente o en un HSM.

# Paso 3. Demostrar PoW

1. En el Dashboard, hacer clic en **Iniciar minado**.
2. Observar el panel **Carrera PoW**: los nodos pasan de `inactivo` a `minando`.
3. Esperar a que uno figure como `ganador`.
4. Abrir **Red y nodos** para ver la carrera completa y la tabla de saldos.

**Resultado esperado:** la altura sube a `1`, el ganador aparece en la carrera y la recompensa queda como pendiente. La cadena sigue válida.

**Qué explicar:** cada nodo prueba nonces disjuntos (`i`, `i+N`, `i+2N`). El primer hash válido detiene a los demás. La recompensa es 50 y madura a las 6 confirmaciones; en esta demo se ve como pendiente, no como saldo disponible.

# Paso 4. Demostrar PoS

1. Hacer clic en **Configurar**.
2. Cambiar el consenso a `PoS — prueba de participación`.
3. Hacer clic en **Aplicar configuración**. La cadena se reinicia.
4. Abrir **Consensos** desde la barra lateral.
5. Verificar que la pestaña activa sea **PoS · apuestas y voto**.
6. En **Bloquear saldo para participar**, escribir `100` para N0, N1 y N2.
7. Hacer clic en **Iniciar ronda PoS**.
8. Cuando la ronda esté en votación, hacer clic en **Sí a todos**.
9. Hacer clic en **Cerrar y certificar**.

**Resultado esperado:** el estado pasa por `APUESTAS`, `SORTEO`, `CANDIDATO` y `VOTACION`; el certificado muestra `V`, `A`, `3V ≥ 2A` y las firmas. El bloque PoS se incorpora a la cadena.

**Demostración opcional de castigo:** reiniciar el estado, volver a PoS, marcar **Proponente deshonesto**, iniciar otra ronda, votar **No a todos** y cerrar. El bloque se rechaza y el proponente pierde su apuesta por la Regla A.

# Paso 5. Demostrar PoA

1. Hacer clic en **Configurar**.
2. Cambiar el consenso a `PoA — prueba de autoridad`.
3. Hacer clic en **Aplicar configuración**. La cadena se reinicia.
4. Abrir **Consensos** y seleccionar la pestaña **PoA · autoridades**.
5. Comprobar que se muestran las autoridades `N0`, `N1` y `N2`.
6. Hacer clic en **Proponer y firmar bloque PoA** tres veces.
7. Después de cada bloque, esperar a que **Altura** y **Proponente** se actualicen.
8. Abrir el desplegable **Ver poa_proof completo**.

**Resultado esperado:** los proponentes son `N0`, `N1` y `N2`, en ese orden. Cada bloque muestra estado `ACEPTADO`, una firma y `poa_proof` con proponente, altura, `pre_hash`, autoridades y firma. La altura final es `3` y la cadena sigue válida.

**Qué explicar:** PoA modela una red permissionada. Las autoridades son instituciones identificadas; el turno es determinista y cada bloque lleva una firma Ed25519. La firma única es una simplificación didáctica: producción requiere 2/3, HSM, revocación y gobernanza.

# Paso 6. Demostrar ZKP

1. Abrir **Prueba ZKP** en la barra lateral.
2. Elegir emisor `N0` y tipo `Inicial`.
3. Mantener el contenido `Declaración de intereses 2026` y el ejercicio `2026`.
4. Hacer clic en **Aleatorio** para generar el secreto.
5. Hacer clic en **Generar prueba**.
6. Verificar que aparece el JSON de la prueba y el `message_hash`.
7. Hacer clic en **Verificar**; debe indicar que la prueba es válida.
8. Hacer clic en **Manipular y verificar**; debe fallar.

**Resultado esperado:** la primera verificación es correcta; la segunda falla porque `s` fue alterado. El secreto no aparece en la respuesta.

**Qué explicar:** Schnorr con Fiat–Shamir demuestra que se conoce `x` tal que `Y = xG`, sin revelar `x`. El desafío incluye emisor y hash para evitar reutilizar la prueba en otra cuenta o declaración. La ZKP no sustituye la firma Ed25519 de la transacción.

# Paso 7. Cadena y alteración

1. Abrir **Cadena**.
2. Desplegar un bloque PoA y mostrar `hash_anterior`, `merkle_root`, `dificultad`, `nonce`, `poa_proof` y las transacciones.
3. En **Demostración de alteración**, elegir índice `1` y campo `hash`.
4. Hacer clic en **Alterar bloque**.

**Resultado esperado:** la métrica **Estado** cambia a `inválida` y se muestra el motivo. La cadena deja de validar.

Para restaurar: abrir **Configurar** y hacer clic en **Reiniciar cadena**, o aplicar de nuevo la configuración.

**Qué explicar:** el hash del bloque y el encadenamiento detectan la alteración. Merkle resume las transacciones; las firmas se verifican en cada nodo.

# Paso 8. Bitácora

1. Abrir **Bitácora**.
2. Probar los filtros **Todo**, **Transacciones**, **Bloques**, **PoS**, **PoA**, **Recompensas** y **Rechazos**.
3. Verificar que los eventos de PoA aparecen con el icono `A` y que los rechazos muestran el motivo.

**Resultado esperado:** la lista se filtra sin recargar la página. La vista muestra hasta los últimos 50 eventos; no es un historial ilimitado.

# Paso 9. Auditoría y cierre

La auditoría no es una vista web. Se muestra desde el repositorio:

```text
AUDITORIA_IA.md
```

Allí están los hallazgos A1–A11, la instrucción, la respuesta, las correcciones y los riesgos residuales. Las pruebas se ejecutan con:

```bash
pytest -q
bandit -q -r nucleo app.py
pip-audit -r requirements.txt
```

**Resultado esperado:** 85 pruebas aprobadas, cobertura 76 %, `bandit` sin hallazgos y `pip-audit` sin vulnerabilidades conocidas.

# Si algo falla

| Síntoma | Causa probable | Solución |
| :--- | :--- | :--- |
| El botón de minado dice **Ir a PoA** o **Ir a PoS** | El modo activo no es PoW | Configurar y cambiar a PoW |
| La pestaña PoA no muestra el botón habilitado | El modo no es PoA | Configurar y aplicar PoA |
| Una transacción se rechaza | Saldo insuficiente, emisor igual a receptor o declaración duplicada | Revisar los valores y reiniciar |
| La cadena está inválida | Se alteró un bloque | Configurar → Reiniciar cadena |
| No aparece el certificado PoS | La ronda no está en votación o no se cerró | Completar votos y pulsar **Cerrar y certificar** |
| El servidor no responde | Proceso detenido o puerto ocupado | Volver a `python app.py` o usar `PORT=5001` |
| La interfaz se ve sin estilos | Caché del navegador | Recargar con `Ctrl + Shift + R` |

# Checklist antes de la demo

- [ ] El servidor responde en `http://127.0.0.1:5000`.
- [ ] La configuración inicial es N = 10, dificultad 3, semilla `demo-2026`.
- [ ] El tema claro está activo y el zoom es 100 %.
- [ ] La barra lateral permanece fija al hacer scroll.
- [ ] Se probó el flujo PoA con tres bloques y aparecieron N0, N1 y N2.
- [ ] Se probó la ZKP con una verificación válida y una manipulación rechazada.
- [ ] Se conoce la ruta de `AUDITORIA_IA.md` y el comando de pruebas.
- [ ] Se sabe que cambiar de modo reinicia la cadena.

# Límites que se deben declarar

El proyecto es un simulador didáctico. No hay red P2P real, persistencia en disco, autenticación de usuarios ni despliegue con TLS. La firma ocurre en el servidor en esta demo. PoA usa una sola firma y tres autoridades fijas; producción requeriría 2/3, HSM, revocación y gobernanza. La cadena conserva hashes y metadatos, no el documento ni los datos personales. Estas limitaciones están documentadas en el reporte y en la auditoría.
