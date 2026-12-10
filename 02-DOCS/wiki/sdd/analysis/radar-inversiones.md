---
type: analysis
title: Análisis — radar-inversiones
description: Comprobación cruzada de spec, plan, tareas y constitución antes de construir.
tags: [sdd, analyze]
timestamp: 2026-12-10T08:10:00Z
topic: sdd
slug: radar-inversiones
verdict: pass
---

# Análisis — radar-inversiones (10/12/2026)

**Veredicto: pasa.** Cada criterio de aceptación tiene tarea y comprobación; ninguna tarea añade algo que la spec no pida; el plan respeta la constitución.

## Criterios de aceptación → tareas
| Criterio (spec) | Tareas | Cómo se comprueba |
| --- | --- | --- |
| Universo completo (7 magníficos, cartera con eToro y cripto, lista de TradingView, S&P 500) | T3 | ejecución real: lista de valores |
| Tarjeta: nota /25, distancia, frase, peso, gráfica, TradingView | T2, T3, T4 | tests + captura |
| Bordes del rango (0, +5,0, +5,1, por debajo con y sin fundamentales) | T2 | tests |
| Preguntas medibles con dato y fecha; cualitativas como opinión | T1, T3, T4, T5 | captura del detalle |
| Reparto en múltiplos de 50 que suma la cifra elegida | T2, T4 | tests + captura |
| Resumen con lo que queda del mes (sin «toca hoy») | T2, T3, T4 | tests + captura |
| Pregunta 23: tendencia, negocio de Coeur, peso | T2, T3, T4 | tests + captura |
| Alertas de TradingView solo para fundamentales que cumplen y por encima del rango | T3, T5, T6 | lista de alertas |
| Sin «compra X» / «vende X» | T4, T5 | búsqueda en textos |
| Solo tickers hacia fuera | T3, T5 | búsqueda de URLs en el código |
| Sin datos no rompe | T2, T3 | tests + ejecución |
| Tarea programada + Telegram de prueba | T5, T6 | lista de tareas + `ok: true` |
| Dashboard sin errores, «i» para lo secundario | T4 | `node --check` + vista previa |
| Diciembre: 1.338,01 € pendientes antes de redondear | T2, T3 | test con los movimientos reales |

## Constitución
Reglas 1 (sin dependencias nuevas: stdlib + PyYAML), 2-4 (tests, `node --check`, resiliencia), 9 (solo tickers; las búsquedas de opiniones llevan nombres de empresas, no datos de Joan), 10 (sin consejos, ×50), 12-14 (sin letra pequeña, plano, alertas al momento) y 15 (decisiones) cubiertas.

## Huecos encontrados y resueltos en el plan
- Símbolos de TradingView sin equivalente directo en Yahoo (FTSE:AW01, TVC:NDQ, TVC:DJI, LSE:VWRA, AMEX:SPY, NASDAQ:GOOG): tabla de equivalencias en `config/radar.yaml`, y lo que no tenga equivalente sale como «sin datos» con el motivo.
- El Telegram solo lleva lo aprobado (valores que cumplen, lo que queda del mes y el enlace): queda escrito en el prompt de la tarea.
- La tarea programada corre en la carpeta principal: la rama se integra en `main` antes de la ejecución de prueba (T6).
- El cupo diario de TradingView: la tarea usa como mucho 1 llamada para la lista y solo mueve las alertas que cambian.
