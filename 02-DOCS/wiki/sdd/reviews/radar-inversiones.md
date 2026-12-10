---
type: review
title: Revisión final — radar-inversiones
description: Revisión de toda la rama del radar contra su spec, con lo que se arregló y lo que se dejó a propósito.
tags: [sdd, review, inversiones, radar]
timestamp: 2026-12-10T12:30:00Z
topic: sdd
slug: radar-inversiones
---

# Revisión final — radar-inversiones (10/12/2026)

Toda la rama `feat/radar-inversiones` contra la spec, con un revisor nuevo (tier 1, sin contexto previo). Veredicto: **sin bloqueos**.

## Lo que encontró
| Id | Qué | Resultado |
|---|---|---|
| L38 | Si Yahoo no daba datos de un valor que solo está en su lista de TradingView, su alerta se quitaba y volvía en la pasada siguiente. | Arreglado: cada valor sin datos lleva su símbolo y el ticker solo también protege su alerta (tests). |
| L39 | La «i» del botón de detalle mide 12 px. | A propósito: es el mismo icono que las demás «i» del dashboard, no texto. |
| L40 | Las notas del 09/12 («posible momento de compra») se ven tal cual. | A propósito: son sus notas, con fecha y dentro del detalle. Joan decide si las deja (Q12). |
| L41 | Faltaban las pruebas de la publicación, la tarea programada y el Telegram. | Se cierran al publicar (ver la verificación). |

## Cada criterio, dónde está y cómo se prueba
| Criterio | Dónde | Prueba |
|---|---|---|
| Los 7 magníficos, su cartera, su lista de TradingView y el S&P 500 | `armar_universo`, `construir` (`src/radar.py`) | `tests/test_radar.py` y la ejecución real (33 valores) |
| Nota /25, distancia, frase, pesos, gráfica y enlace | `analizar_accion`, `tecnica`; ficha en `dashboard/index.html` | tests de las 25 preguntas y de pesos |
| Bordes del rango (+5,1 fuera; 0 y +5,0 dentro) | `distancia`, `veredicto` (`src/radar_reglas.py`) | `tests/test_radar_reglas.py` |
| Datos medibles con fecha y opiniones marcadas | `respuestas_empresa` | `tests/test_radar_reglas.py` |
| Reparto en múltiplos de 50 que suma la cifra | `reparto`, `repartos` | `tests/test_radar_reglas.py` |
| Lo que queda del mes con la cuenta detrás de la «i» | `queda_mes`; pestaña | `tests/test_radar.py` (1.338,01 → 1.350) |
| Bitcoin, Ethereum y Coeur bajo la pregunta 23 | `p23`, `negocio_trimestral` | tests de «sin convicción» |
| Alertas solo para las que cumplen y están por encima | `alerta` en `src/radar.py`, `src/radar_alertas.py` | 31 tests, 14 mutantes y la lista real de TradingView |
| Nunca «compra X» ni «vende X» | `veredicto`, `telegram` | test y búsqueda en el texto |
| A fuera solo tickers | `url_historico`, `url_fundamentales`, `deseada` | test de URLs y cabeceras; test de lo que va a TradingView |
| Valor sin datos o sin historia: dice por qué | `sin_datos` | tests de Yahoo caído |
| Tarea de lunes y jueves y Telegram | tarea programada `radar-inversiones` | ejecución de prueba (verificación) |
| Dashboard sin errores y lo secundario detrás de una «i» | `dashboard/index.html` | `node --check`, vista previa local y URL publicada |

Sin funciones de más: lo que entra en «cumplen» y el diseño de las alertas están en `decisions.md` (Q9 y Q11).
