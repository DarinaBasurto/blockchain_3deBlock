# PROJECT_CONTEXT.md - Contexto General de ManifestaNet

## 1. ¿Qué es ManifestaNet?
Es un sistema web para que los organismos constitucionales autónomos del Estado de México gestionen las declaraciones patrimoniales y de intereses de sus servidores públicos, cumpliendo con la LGRA y la LRAEMM.

**Nombres heredados:** El sistema se conoce como FiscaNet, Concilianet y ManifestaNet. Son el mismo ecosistema.

## 2. La Realidad del Proyecto
No es un proyecto desde cero. Es un ecosistema existente (FiscaNet/ManifestaNet) con reglas ya definidas por la Secretaría de la Contraloría. Nuestro trabajo es adaptarnos a su base de datos, a sus flujos ya establecidos (y en constante cambio/corrección) y entregar los módulos asignados, aprendiendo a operar con la deuda técnica y documental de la empresa.

## 3. El Flujo del Negocio (Resumen)
- El sistema se alimenta del **Padrón** (generado quincenalmente desde SAPP).
- Hay 3 tipos de declaración: **Inicial** (60 días naturales), **Modificación** (Todo mayo, 30 días) y **Conclusión** (60 días tras baja).
- Hay 2 modalidades según el rango del empleado: **Básica** (Pasos 1-12) y **Completa** (Pasos 1-17).
- Los datos se precargan por defecto de la última declaración para facilitar la captura (Reutilización de información).