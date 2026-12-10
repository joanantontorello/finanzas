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
| Tests (`python3 -m unittest discover -s tests`) | 112 tests, OK (en la rama y otra vez en `main` tras unirla) |
| Mutantes de las alertas | 14 de 14 detectados (y 10 de 10 en la primera versión) |
| Ejecución real (`python3 src/radar.py`) | 33 valores y 20 competidores; 32 con precio, 23 con nota (21 completas), 0 sin datos |
| Lo que queda de diciembre | 1.000 € + 394,97 € de ventas − 56,96 € comprados = 1.338,01 € → 1.350 € en múltiplos de 50 (criterio de la spec) |
| Cumplen sus reglas | Microsoft, Micron, AMD, Broadcom, NVIDIA, Meta, Alphabet, Netflix, TSMC, ASML, Tesla y los fondos FTSE All-World y S&P 500 |
| Alertas que pide el radar | Celsius 33,62 $, Apple 323,71 $, Cloudflare 278,64 $, e.l.f. 89,53 $ |
| JavaScript (`node --check`) | sin errores |
| Vista previa local | ordenador, móvil (375 px, sin desbordar), claro y oscuro; sin errores en la consola |
| Llamadas a fuera | Yahoo: solo ticker, fechas y campos (tests con la URL y la cabecera); TradingView: símbolo, precio y un texto sin importes ni enlaces |
| Revisiones | 37 observaciones en 5 tareas: 36 arregladas, 1 a propósito (el 1,5 % justo no cambia la alerta) |

## Al publicar (10/12/2026)
| Qué | Resultado |
|---|---|
| Rama unida a `main` | 5ddce3f (fusión), subida a GitHub; `data/finanzas.db` de la otra sesión sin tocar |
| Publicación | `vercel --prod --yes`: producción «Ready» |
| URL publicada | Abierta en el Chrome de Joan: la pestaña «Radar» carga sin errores en la consola, con 1.350 € por invertir, 13 que cumplen sus reglas, el S&P 500 a −1,6 % y 4 avisos; 23 fichas, ninguna frase de «compra/vende» |
| Letra | La del radar, 14 px o más. Las etiquetas de los cuadros (12 px en mayúsculas), los botones de filtro (13 px) y las «i» son los estilos de todo el dashboard y no se han cambiado |
| Alertas de TradingView | 4 creadas: Celsius 33,62 $, Apple 323,71 $, Cloudflare 278,64 $ y e.l.f. 89,53 $; caducan el 09/01/2027. Con la lista real, el plan no cambia nada (test con esa respuesta) |
| Tarea programada | `radar-inversiones`, lunes y jueves a las 17:30 (puede salir hasta ~15 min después) |
| Ejecución de prueba | 10/12 a las 11:40, sin pedir permisos: informe subido (33836cf), dashboard publicado, alertas sin cambios y Telegram con `ok: true`. Joan confirma que le llegó («Sí, ha llegado») |

## Cómo deshacerlo
1. `git -C /Users/juanan/finanzas revert -m 1 <commit de la fusión>`, `git -C /Users/juanan/finanzas push` y `vercel --prod --yes`: el dashboard vuelve a como estaba.
2. Borrar la tarea programada `radar-inversiones`.
3. Borrar en TradingView las alertas que se llaman «Radar · …» (las de Joan no llevan ese nombre).

Veredicto: **pasa**. Todos los criterios de la spec están comprobados; el último, el Telegram de la ejecución de prueba, lo confirmó Joan el 10/12/2026.
