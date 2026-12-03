# 3deBlock — simulador de blockchain con PoW, PoS y PoA

Simulador didáctico de una blockchain con tres mecanismos de consenso, recompensas con maduración, certificado PoS 2/3, consenso PoA con tres autoridades, castigo por dishonestidad y una prueba de conocimiento cero (Schnorr) aplicada a declaraciones.

El caso de uso es **ManifestaNet**: la cadena guarda el hash y los metadatos mínimos de una declaración; el contenido y los datos personales quedan fuera de la cadena. El proyecto **no** implementa la plataforma legal completa (JWT, SAP, intranet, plazos).

## Requisitos

- Python 3.14 (probado con 3.14.8)
- Opcional: Bun 1.4+ solo para recompilar Tailwind/DaisyUI

## Instalación limpia

```bash
cd /home/sayi/projects/blockchain_3deBlock
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Abrir `http://127.0.0.1:5000`.

La UI ya incluye `static/css/app.css` compilado; no hace falta Node/Bun para ejecutar. Si se modifica el CSS:

```bash
bun install
bun run build:css
```

## Pruebas y auditoría

```bash
source .venv/bin/activate
pytest -q
pytest --cov=nucleo --cov=app --cov-report=term-missing
bandit -r nucleo app.py
pip-audit -r requirements.txt
```

Estado actual: **85 pruebas pasan**, cobertura global 76 %, `bandit` sin hallazgos y `pip-audit` sin vulnerabilidades conocidas.

## Arquitectura

```
app.py                 Rutas Flask, validación de entrada y JSON
nucleo/
  cripto.py            SHA-256, JSON canónico, Ed25519 y PBKDF2
  bloque.py            Transacción, cabecera, bloque, Merkle y cadena
  red.py               Nodo, red en memoria y estado de la simulación
  pow.py               PoW, nonces disjuntos, recompensa y madurez
  pos.py               Apuestas, sorteo, votación 2/3, certificado y slashing
  poa.py               Autoridades, turno rotatorio, firma y validación PoA
  zkp.py               Schnorr con Fiat-Shamir sobre secp256k1
templates/             Vistas Jinja
static/                CSS compilado, JS vanilla y fuentes
tests/                 Suite de la Sección 5 y casos extra
docs/                  Alcance, decisiones y contexto ManifestaNet
```

`app.py` no implementa consenso: delega en `Simulacion` (`nucleo/red.py`).

## Reglas principales

- **N** configurable entre 10 y 20; fuera de rango se rechaza.
- **PoW:** nodo *i* prueba nonces `i, i+N, i+2N...`; al ganar uno se activa `stop_event` y se detienen todos. Desempate por hash lexicográficamente menor.
- **Recompensa:** 50 por bloque; el saldo pasa de pendiente a disponible a las 6 confirmaciones.
- **PoS:** estados `APUESTAS → SORTEO → CANDIDATO → VOTACION → ACEPTADO/RECHAZADO`; sorteo reproducible `SHA256(semilla|prev_hash|número|intento)`; aceptación `3V >= 2A`.
- **Certificado PoS:** el bloque lleva proponente, stakes, votos, `V`, `A` y firmas Ed25519; se verifica sin estado en memoria.
- **PoA:** tres autoridades (N0, N1, N2), turno rotatorio por altura y una firma Ed25519 por bloque; `POST /poa_block` propone y difunde.
- **Castigo:** Regla A (pierde toda la apuesta); Regla B disponible como parámetro de pruebas.
- **Montos:** moneda > 0; declaración = 0; negativos, `NaN` e `Infinity` rechazados.
- **Claves:** derivadas con PBKDF2; no hay claves privadas en texto plano.

## Punto extra: ZKP

Se implementó **Schnorr con Fiat-Shamir** sobre secp256k1 usando `py_ecc`:

- El declarante demuestra conocer un secreto `x` tal que `Y = xG`.
- El desafío incluye dominio, `G`, `Y`, `R`, `message_hash` y **emisor**, evitando replay entre cuentas.
- La prueba es opcional y viaja en `datos["zkp"]`; el nodo la verifica antes de aceptar la transacción.
- La UI permite generarla, verificarla y manipularla para comprobar el rechazo.

Justificación frente a multifirma, Shamir y ring signatures: ZKP aporta privacidad verificable, es demostrable en UI y se integra con la declaración sin cambiar el modelo de bloques. Es educativo, no criptografía de producción: no es constante en tiempo y no sustituye una auditoría formal.

## Demo sugerida

1. Configurar `N=10`, dificultad 3, modo PoW, semilla `demo-2026`.
2. Enviar una transacción monetaria de `N0` a `N1`.
3. Minar y observar la carrera, el ganador y la recompensa pendiente.
4. Cambiar a PoS, repartir apuestas y votar; abrir el certificado del bloque.
5. Cambiar a PoA, abrir la pestaña PoA y proponer un bloque firmado por N0, N1 o N2.
6. Activar proponente deshonesto y comprobar el slashing.
6. Alterar un bloque y verificar que la cadena deja de ser válida.
7. Generar una prueba ZKP y comprobar que el secreto no aparece en la respuesta.

## Documentación

- `docs/ALCANCE.md`: qué entra y qué no del caso ManifestaNet.
- `docs/DECISIONES.md`: reglas y parámetros congelados.
- `REPORTE.md`: decisiones técnicas y justificación del punto extra.
- `AUDITORIA_IA.md`: hallazgos de seguridad, correcciones y riesgos residuales.
- `BACKLOG.md`: estado de implementación.

## Nota sobre el repositorio legado

`blockchain/` es el proyecto anterior y se conserva como referencia. No se importa, no se ejecuta y está excluido de `pytest`, `bandit` y del repositorio git nuevo.
