---
type: verification
title: Verificación de cierre — radar-inversiones
description: Comprobación final de la rama del radar contra su spec, con evidencias y plan para deshacerlo.
tags: [sdd, verification, inversiones, radar]
timestamp: 2026-12-10T12:00:00Z
topic: sdd
slug: radar-inversiones
---

# Verificación de cierre — radar-inversiones (10/12/2026)

Rama `feat/radar-inversiones`, con `main` dentro (sin commits nuevos en `origin/main`). Riesgo de toda la rama: tier 1 (`rsc risk --base main`).

## Evidencias
| Qué | Resultado |
|---|---|
| Tests (`python3 -m unittest discover -s tests`) | 109 tests, OK |
| Mutantes de las alertas | 14 de 14 detectados (y 10 de 10 en la primera versión) |
| Ejecución real (`python3 src/radar.py`) | 33 valores y 20 competidores; 32 con precio, 23 con nota (21 completas), 0 sin datos |
| Lo que queda de diciembre | 1.000 € + 394,97 € de ventas − 56,96 € comprados = 1.338,01 € → 1.350 € en múltiplos de 50 (criterio de la spec) |
| Cumplen sus reglas | Microsoft, Micron, AMD, Broadcom, NVIDIA, Meta, Alphabet, Netflix, TSMC, ASML, Tesla y los fondos FTSE All-World y S&P 500 |
| Alertas que pide el radar | Celsius 33,62 $, Apple 323,71 $, Cloudflare 278,64 $, e.l.f. 89,53 $ |
| JavaScript (`node --check`) | sin errores |
| Vista previa local | ordenador, móvil (375 px, sin desbordar), claro y oscuro; sin errores en la consola |
| Llamadas a fuera | Yahoo: solo ticker, fechas y campos (tests con la URL y la cabecera); TradingView: símbolo, precio y un texto sin importes ni enlaces |
| Revisiones | 37 observaciones en 5 tareas: 36 arregladas, 1 a propósito (el 1,5 % justo no cambia la alerta) |

## Criterios que se comprueban al publicar
- La pestaña «Radar» en la URL publicada, en el ordenador y el móvil.
- Las alertas de TradingView puestas y la lista que devuelve TradingView.
- La tarea programada `radar-inversiones` en la lista de tareas y una ejecución de prueba con el Telegram (`ok: true`). Joan confirma que le ha llegado.

## Cómo deshacerlo
1. `git -C /Users/juanan/finanzas revert -m 1 <commit de la fusión>`, `git -C /Users/juanan/finanzas push` y `vercel --prod --yes`: el dashboard vuelve a como estaba.
2. Borrar la tarea programada `radar-inversiones`.
3. Borrar en TradingView las alertas que se llaman «Radar · …» (las de Joan no llevan ese nombre).

Veredicto: **pasa**, a falta de los criterios de publicación de arriba.
