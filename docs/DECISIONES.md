# Decisiones técnicas congeladas

| Tema | Decisión | Motivo |
|---|---|---|
| Nodos | 10–20, validado en API y núcleo | Requisito de la guía |
| Dificultad | 3–5 en UI; 0–64 en núcleo | Demostración rápida y tests de timeout |
| Semilla | Configurable; entra en el sorteo PoS | Repetibilidad |
| Desempate PoW | Hash lexicográficamente menor; si empatan, ID menor | Regla objetiva y verificable |
| Recompensa | 50 por bloque, madurez 6 | Evitar recompensas inmaduras |
| Slashing | Regla A por defecto; B disponible en tests | Castigo simple y observable |
| Monto monetario | > 0 y finito | Evitar valores inválidos |
| Monto de declaración | Exactamente 0 | Es un registro, no una transferencia |
| Emisor/receptor | Deben ser distintos | Evitar transferencias sin efecto |
| Declaración inicial | Una por emisor y ejercicio | Evitar duplicados |
| ZKP | Schnorr con Fiat–Shamir sobre secp256k1 | Punto extra demostrativo |
| Desafío ZKP | Incluye emisor, mensaje y puntos | Evitar replay entre cuentas/mensajes |
| Claves | PBKDF2-HMAC-SHA256, 200 000 iteraciones | No dejar claves en texto plano |
| PoS | Certificado 2/3 dentro de la cabecera | Validación autocontenida |
| PoA | Tres autoridades (N0–N2), turno rotatorio y una firma por bloque | Modelar una red permissionada con responsabilidad nominal |
| UI | Tailwind + DaisyUI + JS vanilla | UI moderna sin SPA |
| Persistencia | En memoria | Simulador didáctico |

## Notas

- La regla A castiga al proponente deshonesto con toda su apuesta; la regla B queda implementada para pruebas y no se expone en la UI.
- La recompensa se acredita cuando la punta alcanza `altura_del_bloque + 6`.
- El certificado PoS firma `(pre_hash, validador, voto)` y se verifica con las direcciones Ed25519 de los validadores.
- El ZKP es educativo; no es constante en tiempo ni apto para producción.
- PoA usa una firma única como simplificación didáctica. Un despliegue real requeriría 2/3 de firmas, HSMs, revocación de autoridades y gobernanza.
