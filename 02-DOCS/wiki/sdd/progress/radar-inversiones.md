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

## Decision queue
- [review-after] Q1 — «Fundamentales que cumplen» = ingresos que crecen a 3 años, caja libre de 12 meses positiva y deuda neta < 3 años de esa caja, `config/radar.yaml` (reglas.fundamentales) y spec, T1
- [review-after] Q2 — La valoración (PER) se ve en la nota pero no cuenta para «cumple tus reglas», spec (Points to clarify), T2
- [review-after] Q3 — Ventaja competitiva con datos = margen bruto como pista + opinión del agente, spec y plan D3, T2
- [review-after] Q4 — Competidores para comparar el PER, rellenados por el agente, `config/radar.yaml` (competidores), T1
- [review-after] Q5 — Opiniones del agente sin verificar al principio; se verifican 3 por ejecución, `data/radar_opiniones.json` y plan D9, T5
- [review-after] Q6 — Lo que queda del mes = inversión del presupuesto + ventas del mes − compras del mes, según los extractos importados, spec y plan D5, T2
- [review-after] Q7 — Reparto: en tu rango = parte entera, tramos pequeños = media parte, ordenados por nota, spec y plan D6, T2
- [review-after] Q8 — Umbrales de las estrellas (crecimiento, margen bruto, deuda/caja, PER, distancia), plan D3 y `config/radar.yaml` (reglas.estrellas), T2
