---
type: progress
title: Progreso — radar-inversiones
description: Diario de la construcción del radar (append-only) y cola de decisiones para Joan.
tags: [sdd, progress, inversiones, radar]
timestamp: 2026-12-10T08:15:00Z
topic: sdd
slug: radar-inversiones
---

# Progreso — radar-inversiones

Modo: **piloto automático** (Joan, 10/12/2026: «Sí, hazlo hasta el final»). Rama `feat/radar-inversiones` en `.worktrees/radar-inversiones`.

## Diario
- 2026-12-10 · Spec aprobada, plan y análisis escritos (veredicto: pasa). Constitución ratificada.
- 2026-12-10 · T1 checklist de WIT en el wiki y en `config/radar.yaml` (25 preguntas, reglas, competidores). Revisión: arreglos en 9ef6d66.
- 2026-12-10 · T2 motor de reglas (`src/radar_reglas.py`): rango, estrellas, PER, lo que queda y reparto. Revisión tier 1: L4–L10 arreglados (2b26ef1).
- 2026-12-10 · T3 informe con datos reales (`src/radar.py`, `src/radar_datos.py`, opiniones verificadas con fuentes). Revisión tier 1: L11–L17 arreglados, 5 mutantes muertos (771d888).
- 2026-12-10 · T4 pestaña «Radar» del dashboard (8088a34). Probada en local en ordenador, móvil, claro y oscuro. Revisión tier 1: 7 detalles menores (L18–L24) arreglados (a4b6a44).
- 2026-12-10 · T5 alertas de TradingView (`src/radar_alertas.py`), wiki (`sistema.md`, `index.md`, README) y tarea programada `radar-inversiones`. Revisión tier 1: L25–L31; el programa se rehízo para que mande la lista de TradingView (alertas «Radar · …») en vez de un fichero propio: sin informe no toca nada, las repetidas se quitan solas y sin datos se dejan (19 tests, 10 mutantes muertos).
- 2026-12-10 · T5 ronda 2: 6 observaciones (L32–L37), todas arregladas en 0bea9a7: las alertas no se rehacen si TradingView escribe un dato de otra forma, cada alerta cuenta una vez y ante cualquier fallo no se toca nada.
- 2026-12-10 · Cierre: verificación contra `main` (pasa, `verifications/radar-inversiones-2026-12-10.md`) y revisión final de toda la rama (`reviews/radar-inversiones.md`): L38 arreglado (un valor sin datos que solo está en su lista conserva su alerta), L39 y L40 a propósito, L41 se cierra con las pruebas de la publicación. Alertas puestas en TradingView: Celsius, Apple, Cloudflare y e.l.f.; la lista real de TradingView no cambia nada en la siguiente pasada (test con la respuesta real).
- 2026-12-10 · Aterrizaje: unido a `main` con una fusión (5ddce3f) y subido. No se abrió petición de cambios: aquí no hay `gh` ni conector de GitHub, el proyecto trabaja directamente en `main` (abierto por decisión del proyecto, `.rsc/.no-trunk-guard`) y `CLAUDE.md` pide subir y publicar sin preguntar. Riesgo tier 1, sin entradas que bloqueen. Publicado en Vercel y comprobado en el Chrome de Joan. Tarea programada `radar-inversiones` creada.
- 2026-12-10 · Ejecución de prueba de la tarea programada: bien a la primera (33836cf, publicado, Telegram `ok: true`). Joan confirma que le llegó el Telegram. Verificación cerrada: el radar queda terminado.

## Decision queue
- [review-after] Q1 — «Fundamentales que cumplen» = ingresos que crecen a 3 años, caja libre de 12 meses positiva y deuda neta < 3 años de esa caja, `config/radar.yaml` (reglas.fundamentales) y spec, T1
- [review-after] Q2 — La valoración (PER) se ve en la nota pero no cuenta para «cumple tus reglas», spec (Points to clarify), T2
- [review-after] Q3 — Ventaja competitiva con datos = margen bruto como pista + opinión del agente, spec y plan D3, T2
- [review-after] Q4 — Competidores para comparar el PER, rellenados por el agente, `config/radar.yaml` (competidores), T1
- [review-after] Q5 — Opiniones del agente sin verificar al principio; se verifican 3 por ejecución, `data/radar_opiniones.json` y plan D9, T5
- [review-after] Q6 — Lo que queda del mes = inversión del presupuesto + ventas del mes − compras del mes, según los extractos importados, spec y plan D5, T2
- [review-after] Q7 — Reparto: en tu rango = parte entera, tramos pequeños = media parte, ordenados por nota, spec y plan D6, T2
- [review-after] Q8 — Umbrales de las estrellas (crecimiento, margen bruto, deuda/caja, PER, distancia), plan D3 y `config/radar.yaml` (reglas.estrellas), T2
- [review-after] Q9 — Bitcoin, Ethereum y Coeur (pregunta 23), las criptos y los índices no entran en «cumplen», en el reparto ni en las alertas; los fondos sí entran en «cumplen» y en el reparto, `src/radar.py` (construir) y `tests/test_radar.py`, T3
- [review-after] Q10 — Solo se revisa la lista «Watchlist» de TradingView: TTWO, que está en su lista roja, queda fuera, `data/watchlist_tv.json`, T3
- [review-after] Q11 — Alertas: se reconocen por el nombre «Radar · …» (las demás no se tocan); saltan una vez y se vuelven a poner en la siguiente pasada si el valor sigue por encima de su rango; se ponen de nuevo con menos de 7 días; 1,5 % justo no las cambia; el texto no lleva el enlace al dashboard, `src/radar_alertas.py`, T5
- [review-after] Q12 — Las notas del 09/12 de `config/radar.yaml` («posible momento de compra», «compra posible») salen con su fecha en «Tus notas», dentro del detalle de cada ficha; el radar no las reescribe: Joan decide si las deja o las borra, `config/radar.yaml` (notas), cierre
