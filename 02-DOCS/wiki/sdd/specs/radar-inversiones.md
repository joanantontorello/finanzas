---
type: spec
title: Spec — Radar de inversiones (agente de lunes y jueves)
description: QUÉ y POR QUÉ del agente que revisa los valores de Joan con su checklist de WIT y le deja un informe para su DCA.
tags: [sdd, spec, inversiones, radar]
timestamp: 2026-12-09T18:00:00Z
topic: sdd
slug: radar-inversiones
status: approved
---

# Spec — Radar de inversiones (agente de lunes y jueves)

> Slug: `radar-inversiones` · Status: approved · Created: 2026-12-09 · Clarified: 2026-12-10 · Approved: 2026-12-10 (Joan: «Sí, hazlo hasta el final»)
> Inherits: [constitution](../constitution.md) v1.0.0

## Problem & why
Joan invierte cada semana (DCA, compra periódica) y decide él con la checklist de WIT Academy: 25 preguntas en 6 bloques y una nota de 5 apartados. Hoy el radar solo le da la distancia a las medias de unas pocas acciones. El resto lo hace a mano o no lo hace: los fundamentales, el peso de cada acción, cuánto toca invertir y cómo repartirlo en múltiplos de 50. Mientras tanto NVIDIA ya es el 41 % de sus acciones y tiene Bitcoin, Ethereum y Coeur Mining sin convicción, sin una regla de venta escrita. WIT lo dice claro: «la convicción se construye con conocimiento, no con emociones».

## Cost of not building it
Hacerlo a mano cuesta 1-2 horas por semana para unos 30 valores, y por eso no se hace entero. El coste real es de disciplina: comprar fuera de su zona, subir la concentración sin verlo o mantener lo que no le convence sin una regla. No es una pérdida de dinero segura; es decidir sin aplicar sus propias reglas.

## The cheapest alternative
Lanzar `python3 src/radar.py` a mano y pedir la skill `analisis-empresa-wit` empresa por empresa. No basta: no junta todos los valores en una vista, no aplica su límite de peso ni el reparto en múltiplos de 50, no mira sus reglas de venta y depende de que se acuerde dos veces por semana.

## Goals
- Lunes y jueves, a una hora fija con la bolsa de EE. UU. abierta, Joan tiene un informe nuevo sin pedirlo.
- El radar ordena la información y Joan decide: siempre enseña la distancia exacta a la media y los datos; las marcas de «cumple tus reglas» solo ayudan a leerlo rápido.
- Cada valor sale con su nota de WIT (5 apartados de 1 a 5 estrellas, sobre 25), si cumple o no sus reglas y por qué en una frase, una gráfica pequeña con la media de 200 sesiones y el enlace a TradingView.
- Arriba del todo: lo que queda por invertir este mes (en múltiplos de 50) y en qué valores se cumplen sus reglas.
- Para Bitcoin, Ethereum y Coeur Mining (pregunta 23): la tendencia, el negocio de Coeur y su peso en la cartera.
- Un aviso corto por Telegram: qué valores cumplen sus reglas, lo que queda por invertir este mes y el enlace.
- Un aviso de TradingView en el momento en que un valor con fundamentales que cumplen entra en su zona («cuando pasa X, entonces Y»).

## Non-goals / out of scope
- Comprar o vender nada, ni conectarse a Trade Republic o eToro.
- Recomendar: nunca «compra X» ni «vende X».
- Datos de pago, servicios nuevos o librerías nuevas.
- Apuntar compras desde el dashboard: el informe usa los extractos importados y dice hasta qué fecha.
- Pasar la checklist de empresas a fondos, cripto o índices: ahí solo se mira el precio frente a la media y el peso.
- Precios objetivo de analistas, predicciones o backtests.
- Cambiar el cierre mensual, el presupuesto o las categorías.
- Investigar de nuevo todas las empresas en cada ejecución: las opiniones del agente se renuevan como mucho una vez al mes o tras resultados.
- Decidir por Joan: ni «toca invertir hoy X €» ni un límite de peso que bloquee. Cuándo invierte y cuánto en cada momento lo decide él.
- Alertas de TradingView para valores cuyos fundamentales no cumplen.

## Users & context
Solo Joan. No es técnico: lo quiere claro, visual y sin letra pequeña. Compra en Trade Republic (y NVIDIA también en eToro) en importes redondos, sigue a WIT Academy y mira TradingView. Ve el dashboard (Vercel, protegido con su cuenta) y recibe avisos en su bot de Telegram.

## What the user can do
- Abrir el informe en la pestaña «Radar» de su dashboard. Solo él: la página pide su cuenta de Vercel.
- Recibir el aviso de Telegram de lunes y jueves y abrir el informe desde el enlace.
- Tocar un valor para ver los 5 apartados de WIT con sus datos (detrás de una «i») y abrir su gráfica en TradingView.
- Elegir cuánto va a invertir en un momento dado y ver cómo queda repartido entre los valores que cumplen sus reglas, en múltiplos de 50 (él pone la cifra; el radar solo hace la cuenta).
- Pedir el radar cuando quiera («pasa el radar») y cambiar sus reglas o su lista hablando con Claude.
- Recibir un aviso de TradingView cuando un valor entra en su zona de compra (si lo acepta).

## What result they get
Referencia: el boceto de abajo, que Joan aprueba con esta spec (el aspecto final sigue el diseño plano del dashboard actual).

```text
RADAR · lunes 14/12 · datos de las 17:30
┌──────────────────────────────────────────────────────────────┐
│ Queda por invertir en diciembre: 1.350 €                  (i)│
│ Cumplen tus reglas: Microsoft · AMD · Amazon                 │
│ Si hoy inviertes [100] [150] [200] [300] € → 100 + 50 + 50   │
│ S&P 500: 1,8 % por debajo de su media de 200                 │
└──────────────────────────────────────────────────────────────┘
┌ Microsoft ───────────────────────── 19/25 ★★★★ ─────────────┐
│ ✅ Cumple tus reglas: 2,1 % sobre la media de 200 (tu rango, │
│    de 0 a +5 %) y fundamentales que cumplen.                 │
│ Pesa 0 % de tus acciones · 0 % de la cartera                 │
│ [gráfica de 1 año: precio + media de 200]   TradingView ↗    │
│ (i) Calidad ★★★★ · Ventaja ★★★★★ · Solidez ★★★★★ ·          │
│     Valoración ★★★ · Entrada ★★★★  + opinión del agente      │
└──────────────────────────────────────────────────────────────┘
┌ Sin convicción: Bitcoin · Ethereum · Coeur Mining ──────────┐
│ Pregunta 23 · tendencia, negocio de Coeur y peso, con datos │
└──────────────────────────────────────────────────────────────┘
```

Telegram (ejemplo): «📡 Radar del lunes 14/12: cumplen tus reglas Microsoft, AMD y Amazon. Te quedan 1.350 € por invertir en diciembre. → enlace».

## What it must respect
- Constitución: reglas 9 (solo tickers hacia fuera), 10 (sin consejos, múltiplos de 50), 12-13 (sin letra pequeña, diseño plano), 2-4 (tests, `node --check`, una fuente caída no rompe nada) y 7 (publicar).
- La checklist actual de Joan (`02-DOCS/wiki/inversiones/checklist.md`) se fusiona con la de WIT sin perder nada.
- Los 7 magníficos van siempre (`config/radar.yaml`). Lo que tiene en cartera entra solo, también la NVIDIA de eToro.
- Rotación de capital: lo que vende se recompra el mismo mes, aparte de la inversión normal; la inversión del presupuesto es neta (compras − ventas).
- La vista Inversiones, el resto del dashboard y el uso actual de `python3 src/radar.py --repartir … --partes … --medias …` siguen funcionando.
- La tarea `cierre-finanzas-mensual` no cambia.

## How it proves it
- Tests de `unittest` del motor de reglas: los bordes de la zona de compra, el límite de peso, el reparto en múltiplos de 50, las reglas de venta, las estrellas, el PER y los valores sin datos. Evidencia: la salida de `python3 -m unittest discover -s tests -v`.
- Una ejecución real que imprime cuántos valores tienen precios y fundamentales, y guarda el informe. Evidencia: la salida y el fichero del informe.
- La vista en la vista previa local (ordenador y móvil) sin errores de JavaScript, y después en la URL publicada. Evidencia: capturas y `node --check`.
- Una búsqueda en el código que llama a servicios externos: solo viajan tickers.
- La tarea programada aparece en la lista de tareas y una ejecución de prueba manda el Telegram (respuesta `ok: true`). Joan confirma que le ha llegado.

## Behaviour
- Main path: lunes y jueves a las 17:30 (hora de Madrid) se actualiza el proyecto, se lee la lista de TradingView, se calculan los datos de cada valor, se aplican sus reglas, se escribe el informe, se publica el dashboard, se manda el Telegram y se ponen al día las alertas de TradingView.
- Reglas de compra de Joan: (1) distancia a la media de 200 entre 0 y +5 % → en su rango; (2) por debajo de la media → solo cuenta si los fundamentales cumplen, y en tramos pequeños (media parte en el reparto); (3) más de +5 % → fuera de su rango. Siempre se enseña la distancia exacta. El peso se enseña (en sus acciones y en toda la cartera) pero no bloquea.
- Edge cases: un valor con menos de 200 sesiones (SpaceX, Anthropic) sale «sin media de 200 todavía» y fuera de su rango; fondos, cripto e índices solo con precio y peso; empresa con pérdidas: PER «no aplica»; mercado cerrado o festivo: último cierre y se dice; nada que invertir este mes: «este mes ya está»; en el reparto, más valores que partes de 50: primero los de mejor nota y el resto listados; compras hechas después del último extracto: el informe dice hasta qué fecha cuenta.
- Error paths: Yahoo caído para un valor: sale «sin datos» y el resto sigue; TradingView sin cupo: se usa la última lista guardada; Telegram falla: el informe se publica igual y se anota; la publicación falla: el Telegram lo dice.

## Acceptance criteria
- Given su configuración y su cartera, When se ejecuta el radar, Then el informe (pestaña «Radar») incluye los 7 magníficos, todo lo que tiene en cartera (Trade Republic, la NVIDIA de eToro, Bitcoin, Ethereum y Coeur Mining), todos los valores de su lista de TradingView y el S&P 500.
- Given una acción con datos, When se abre el informe, Then sale con su nota sobre 25 en 5 apartados de estrellas, la distancia exacta a la media de 200, si cumple sus reglas con una frase que dice por qué, su peso en sus acciones y en la cartera, una gráfica de un año con la media de 200 y el enlace a TradingView.
- Given una acción a +5,1 % de su media, When se aplica la regla, Then sale fuera de su rango; a 0 % y a +5,0 %, dentro; por debajo de la media, dentro solo si sus fundamentales cumplen y marcada como «tramos pequeños».
- Given las preguntas medibles (7, 8, 10, 14-20), When se abre el detalle, Then cada una enseña su dato con su fecha; las cualitativas (1-6, 9, 11-13, 21-22) salen en una línea marcada como opinión del agente.
- Given el resumen, When Joan elige cuánto invertir, Then el reparto entre los valores que cumplen sus reglas da importes múltiplos de 50 que suman esa cifra (si no llega a 50 por valor, se reparte entre los de mejor nota).
- Given el resumen, When se abre, Then enseña lo que queda por invertir este mes en múltiplos de 50, con la cuenta detrás de la «i»; no dice cuánto invertir hoy.
- Given Bitcoin, Ethereum y Coeur Mining, When se abre el informe, Then se ven, bajo la pregunta 23: su tendencia (distancia a la media de 200, cuántas sesiones lleva por debajo y si la media sube o baja), el negocio de Coeur (ingresos, beneficio, caja y deuda por trimestre) y el peso de cada una en la cartera.
- Given los valores con fundamentales que cumplen y que están por encima de su rango, When termina la ejecución, Then cada uno tiene una alerta de TradingView a +5 % de su media de 200 (creada o puesta al día); los demás no tienen.
- Given el informe y el Telegram, When se leen, Then ninguna frase dice «compra X» ni «vende X».
- Given las llamadas a servicios externos, When se revisan, Then solo llevan tickers.
- Given un valor sin historia suficiente o sin datos, When se ejecuta, Then la ejecución termina y ese valor dice por qué no tiene nota.
- Given lunes y jueves a las 17:30 (Madrid), When llega la hora, Then la tarea programada se ejecuta; la ejecución de prueba ha mandado el Telegram con el enlace.
- Given el dashboard publicado, When Joan abre el radar en el ordenador o el móvil, Then carga sin errores y lo secundario está detrás de una «i».
- Given diciembre de 2026, When se calcula lo que toca, Then sale de 1.000 € del presupuesto + 394,97 € de ventas − 56,96 € ya comprados = 1.338,01 € netos pendientes (antes de redondear).

## Points to clarify
- **suposición tomada** — Los números salen de Yahoo (precios y fundamentales); TradingView da la lista, las alertas y los enlaces. *Base:* las medias de 50 y 200 de Yahoo y de TradingView coinciden al céntimo (MSFT, NVDA, CDE, BTC y S&P 500, 09/12/2026); el conector de TradingView no da fundamentales y tiene un cupo diario de consultas; el resumen de Yahoo con PER previsto está bloqueado y la SEC pide un email de contacto. *Riesgo:* si Yahoo cambia, los valores salen «sin datos» hasta adaptarlo.
- **suposición tomada** — «Fundamentales que cumplen» = los ingresos crecen (3 años), genera caja (flujo de caja libre de 12 meses positivo) y su deuda neta se paga con menos de 3 años de esa caja. *Base:* preguntas 7 y 10 de WIT, medibles con datos. *Riesgo:* si Joan quiere otros umbrales, se cambian en `config/radar.yaml`.
- **suposición tomada** — La valoración (PER frente a su media de 4 años y a sus competidores) se ve en la nota pero no cuenta para «cumple tus reglas». *Base:* WIT pide mirarla; la decisión es de Joan. *Riesgo:* bajo, se ve en las estrellas.
- **suposición tomada** — Ventaja competitiva con datos = el margen bruto como pista, más una línea de opinión del agente. *Base:* el margen alto suele indicar poder de precio; el resto es cualitativo. *Riesgo:* pista imperfecta (por eso va marcada).
- **suposición tomada** — Competidores para comparar el PER: una lista por empresa en `config/radar.yaml` que rellena el agente y Joan puede cambiar.
- **suposición tomada** — Las opiniones del agente (negocio, CEO, ventaja, riesgos) se renuevan como mucho cada 30 días o tras resultados, 3 empresas por ejecución como máximo.
- **suposición tomada** — Lo que queda por invertir = la inversión neta del presupuesto de ese mes + lo vendido en el mes (rotación) − lo comprado en el mes, según los extractos importados. Si el mes no tiene presupuesto propio, vale la versión vigente. Su regla del 20-30 % de los ingresos se enseña detrás de la «i». *Base:* `data/presupuesto.json` y la regla de rotación del wiki. *Riesgo:* las compras posteriores al último extracto no se ven; el informe dice la fecha.
- **suposición tomada** — En el reparto, los valores en su rango cuentan como parte entera y los de «tramos pequeños» (por debajo de la media) como media parte, ordenados por nota. *Base:* su regla de «medias» del reparto y «comprar progresivamente» (pregunta 20). *Riesgo:* bajo; él elige la cifra.
- **decisión diferida** — Apuntar compras desde el dashboard y comparar con el informe anterior.
- **área no formulable** — Cómo crece el radar cuando entren 10.000 €/mes (más valores, más partes).

## Clarifications
- 2026-12-10 · ¿Cuándo cuenta un valor como «en zona»? → De 0 a +5 % sobre la media de 200; por debajo de la media también, solo si los fundamentales cumplen y en tramos pequeños. → Joan: «prefiero que el reporte me diga la distancia que hay, y el resto de datos para tomar yo la decisión… que me facilite organizar la información». Por eso el radar siempre enseña la distancia exacta y no decide.
- 2026-12-10 · ¿Peso máximo por acción? → Sin límite: se enseña el peso en sus acciones y en toda la cartera, sin marcar nada. → Prefiere decidir él.
- 2026-12-10 · ¿Qué enseña la pregunta 23 para Bitcoin, Ethereum y Coeur? → Tendencia, negocio de Coeur y peso en la cartera (no «lo que pusiste»). → Elección de Joan.
- 2026-12-10 · ¿Escala de la nota? → Las 5 estrellas de WIT, sobre 25. → Igual que su checklist; se ve en qué apartado flojea.
- 2026-12-10 · ¿Cuánto toca en cada revisión? → Solo lo que queda del mes y en qué valores se cumplen sus reglas; cuándo y cuánto lo decide él. → Elección de Joan.
- 2026-12-10 · ¿Dónde se ve y qué lleva el Telegram? → Pestaña «Radar» en el dashboard + Telegram con los valores que cumplen, lo que queda por invertir este mes y el enlace. → Joan da el OK a que esa cifra vaya por Telegram.
- 2026-12-10 · ¿Hora? → Lunes y jueves a las 17:30 (Madrid). → La bolsa lleva 2 horas abierta y le deja margen hasta las 19:00.
- 2026-12-10 · ¿Alertas de TradingView? → Sí, solo para los valores con fundamentales que cumplen y que están por encima de su rango; el radar ajusta el nivel cada lunes y jueves. → Aviso al momento («cuando pasa X, entonces Y») sin llenar su cupo de alertas.
