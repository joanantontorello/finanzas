---
type: plan
title: Plan — Radar de inversiones
description: Cómo se construye el radar de la spec radar-inversiones, y sus tareas.
tags: [sdd, plan, inversiones, radar]
timestamp: 2026-12-10T08:00:00Z
topic: sdd
slug: radar-inversiones
spec: ../specs/radar-inversiones.md
status: approved
---

# Plan — Radar de inversiones

> Spec: [radar-inversiones](../specs/radar-inversiones.md) (aprobada por Joan el 10/12/2026, «hasta el final») · Constitución v1.0.0

## Enfoque

Python calcula todo y deja un JSON; el dashboard solo lo pinta; el agente programado hace lo que Python no puede (leer la lista y poner alertas en TradingView, opiniones, Telegram, publicar).

```text
lunes/jueves 17:30 ─► tarea programada (Claude)
   1 git pull
   2 TradingView: lista ─► data/watchlist_tv.json            (1 llamada; si no hay cupo, la última copia)
   3 opiniones caducadas (≤3) ─► data/radar_opiniones.json   (búsqueda web: solo nombres y tickers)
   4 python3 src/radar.py ─► data/radar.json + dashboard/radar.json
        Yahoo (solo tickers): cierres diarios 2 años + fundamentales anuales y trimestrales
        local: dashboard/data.json (posiciones), data/finanzas.db (inversión del mes), data/presupuesto.json
   5 alertas de TradingView según radar.json["alertas"] ─► data/radar_alertas.json (ids y niveles)
   6 commit + push + vercel --prod --yes
   7 Telegram (skill telegram-notify): valores que cumplen + lo que queda del mes + enlace
```

## Piezas

| Pieza | Qué hace |
| --- | --- |
| `src/radar_reglas.py` (nuevo) | Funciones puras, con tests: distancia y tendencia, soportes, rango de compra de Joan, fundamentales que cumplen, PER actual e histórico, estrellas de los 5 apartados, frase del veredicto, lo que queda del mes, reparto en múltiplos de 50, pregunta 23. |
| `src/radar_datos.py` (nuevo) | Yahoo: cierres diarios (reusa la descarga de `cartera.py`) y fundamentales (`fundamentals-timeseries`, sin cookie). Caché local `data/radar_cache.json` (fuera de git) para usar la última copia si Yahoo falla. Traduce los símbolos de TradingView a Yahoo. |
| `src/radar.py` | Orquesta: arma la lista (siempre + radar + cartera + lista de TradingView + referencia), baja datos en paralelo (4 hilos), aplica reglas y escribe el informe. Mantiene `--repartir/--partes/--medias`. |
| `config/radar.yaml` | + `reglas` (rango, fundamentales, estrellas), `checklist` (las 25 preguntas: bloque, tipo dato/opinión/Joan y cómo se mide), `competidores`, `sin_conviccion`, `tradingview` (equivalencias), `referencia` y `dominios` (logos). |
| `dashboard/index.html` | Pestaña «Radar»: resumen (queda del mes + cumplen + calculadora + S&P 500), tarjetas por valor (nota, estrellas, veredicto, peso, gráfica SVG de 1 año con la media de 200, TradingView), detalle detrás de la «i», bloques «Sin convicción (pregunta 23)» y «Fondos». |
| `02-DOCS/wiki/inversiones/checklist.md` | Checklist de WIT entera + reglas de Joan + cómo mide el radar cada pregunta. |
| Tarea programada `radar-inversiones` | `30 17 * * 1,4` (hora del Mac, Madrid). El prompt sigue los pasos de arriba. |

## Decisiones técnicas

- **Datos (D1):** Yahoo para todos los números; TradingView para lista, alertas y enlaces (ver `decisions.md`). Solo viajan tickers.
- **PER (D2):** PER actual = k × precio × acciones / beneficio de los 4 últimos trimestres. k se calibra con el PER trimestral de Yahoo del último trimestre (absorbe ADR, otras monedas y acciones diluidas): MSFT 1,00, NVDA 1,01, AAPL 1,02, MCD 1,01, TSM 6,2 (ADR de 5 acciones en dólares taiwaneses). PER histórico = media de k × precio al cierre de cada ejercicio × acciones / beneficio del ejercicio (hasta 4 años con beneficio). Sin PER de Yahoo, k = 1. Con pérdidas: «no aplica».
- **Estrellas (D3):** Calidad = crecimiento anual de ingresos a 3 años (≥20 % 5 · ≥10 % 4 · ≥5 % 3 · ≥0 % 2 · <0 1), −1 si el margen operativo cae más de 3 puntos o hay pérdidas. Ventaja = margen bruto (≥60 % 5 · ≥45 % 4 · ≥30 % 3 · ≥15 % 2 · <15 1). Solidez = caja libre de 12 meses y deuda neta (caja ≥ deuda 5 · deuda neta ≤ 1 año de caja libre 4 · ≤ 3 años 3 · más 2; sin caja libre: 2 si caja ≥ deuda, si no 1). Valoración = PER actual / PER histórico (≤0,8 5 · ≤0,95 4 · ≤1,1 3 · ≤1,3 2 · más 1; con pérdidas 1; sin histórico, contra la mediana de sus competidores). Entrada = distancia a la media de 200 (0 a +5 % 5 · −5 a 0 % 4 · −15 a −5 % 3 · +5 a +10 % 3 · más abajo o +10 a +20 % 2 · más de +20 % 1). Una nota con un apartado sin datos se enseña incompleta («16/20, falta valoración»).
- **Rango y veredicto (D4):** 0 ≤ distancia ≤ 5 → «en tu rango»; por debajo → «por debajo: tramos pequeños» si los fundamentales cumplen; +5 % → fuera. «Cumple tus reglas» = rango (o tramos) + fundamentales que cumplen. Fondos e índices: solo rango. Sin media de 200 (menos de 200 sesiones): sin veredicto.
- **Lo que queda del mes (D5):** versión del presupuesto del mes (la `solo` de ese mes o la última vigente) → `inversion_mensual` − inversión neta del mes en la base (compras − ventas, `importe × participación`). Redondeo al múltiplo de 50 más cercano; la cuenta exacta y la banda del 20-30 % de `ingreso_mensual` van a la «i».
- **Reparto (D6):** precalculado en Python para cada cifra de 50 en 50 hasta lo que queda del mes, con `repartir()`: valores en su rango = parte entera, tramos = media parte, por nota; si no llega a 50 por valor, entran los de mejor nota. El dashboard solo lo enseña.
- **Gráfica (D7):** 1 año, un punto cada 5 sesiones contando hacia atrás desde hoy (el último es el cierre de hoy), con la media de 200 en esos mismos puntos. SVG dibujado en el dashboard, sin librerías.
- **Alertas (D8):** `radar.json["alertas"]` = valores con fundamentales que cumplen y distancia > +5 %: símbolo de TradingView y precio = media de 200 × 1,05, condición «cruza hacia abajo». El agente solo crea, mueve (si el nivel cambia más de un 1,5 %) o borra; guarda ids y niveles en `data/radar_alertas.json` para no gastar consultas.
- **Opiniones (D9):** `data/radar_opiniones.json` por ticker: negocio (con el CEO), ventaja, riesgos, fecha y `verificada`. Las primeras las escribe Claude sin verificar; el agente verifica 3 por ejecución (las más viejas o tras resultados) y siempre van marcadas como opinión.

## Tareas

| # | Tarea | Criterio de hecho | Riesgo previsto | Comprobación |
| --- | --- | --- | --- | --- |
| T1 | Checklist de WIT en el wiki y en `config/radar.yaml` (25 preguntas, reglas, competidores, equivalencias) | Las 25 preguntas y la nota de 5 apartados en los dos sitios, sin perder nada de la versión de Joan | tier 0-1 | lectura + `python3 -c "yaml.safe_load(...)"` |
| T2 | Motor de reglas `src/radar_reglas.py` con tests (TDD) | Tests de bordes en verde: rango (0, +5,0, +5,1, negativo con y sin fundamentales), estrellas, PER (pérdidas, sin Yahoo), soportes, tendencia, lo que queda del mes, reparto ×50, venta P23 | tier 1 | `python3 -m unittest discover -s tests -v` |
| T3 | Datos y orquestación (`src/radar_datos.py`, `src/radar.py`) | Una ejecución real con todos los valores de la spec; los que no tienen datos dicen por qué; solo tickers hacia fuera; `--repartir` sigue igual | tier 1 | ejecución real + `grep` de URLs + test del CLI |
| T4 | Pestaña «Radar» del dashboard | Carga sin errores en ordenador y móvil; nada secundario a la vista; diseño plano | tier 1 | `node --check` + vista previa local con capturas |
| T5 | Opiniones iniciales, wiki del sistema y tarea programada (+ alertas) | Tarea `radar-inversiones` creada; prompt con los 7 pasos; wiki enlazado | tier 1 (tarea = siempre con persona: OK de Joan en la spec) | `list_scheduled_tasks` |
| T6 | Cierre: verify, revisión final, publicar y ejecución de prueba | Desplegado, Telegram de prueba con `ok: true`, alertas creadas | — | URL, respuesta de Telegram, lista de alertas |
