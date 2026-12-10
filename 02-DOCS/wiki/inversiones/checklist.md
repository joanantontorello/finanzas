# Checklist de compra de Joan (WIT Academy + sus reglas)

> Actualizada el 10/12/2026 (antes: borrador del 09/12/2026). La aplica el radar (`python3 src/radar.py`) los lunes y jueves a las 17:30 y la deja en la pestaña «Radar» del dashboard. **No es una recomendación:** el radar ordena la información, aplica estas reglas y hace las cuentas; Joan decide y compra. Las reglas en formato de datos están en `config/radar.yaml` (`reglas` y `checklist`).

## Sus reglas (las que aplica el radar)
- **Rango de compra:** de **0 a +5 %** sobre la media de 200 sesiones → «en tu rango». A 0 % y a +5,0 % está dentro; a +5,1 %, fuera.
- **Por debajo de la media:** solo cuenta si los fundamentales cumplen, y **en tramos pequeños** (media parte en el reparto). Si no cumplen, no cuenta.
- **Más de +5 %:** fuera de su rango. Si los fundamentales cumplen, tiene una alerta de TradingView a +5 % de la media para avisarle cuando baje hasta ahí.
- **Siempre se enseña la distancia exacta** y los datos. «Cumple tus reglas» solo ayuda a leer rápido; la decisión es suya.
- **Fundamentales que cumplen** (preguntas 7 y 10): los ingresos crecen (crecimiento anual a 3 años mayor que 0 %), genera caja (caja libre de los 12 últimos meses positiva) y su deuda neta se paga con menos de 3 años de esa caja. La valoración (PER) se ve en la nota, pero no cuenta para «cumple».
- **Fondos, cripto e índices:** solo el precio frente a la media de 200 y el peso; la checklist de empresas no se les aplica.
- **Sin media de 200** (menos de 200 sesiones en bolsa, como SpaceX o Anthropic): sin veredicto, se dice por qué.
- **Peso por acción: sin límite.** Se enseña cuánto pesa en sus acciones y en toda la cartera, sin marcar nada (decisión del 10/12/2026). Referencia: NVIDIA era el 41 % de sus acciones el 06/12/2026.

## Radar (qué valores mira)
- **Siempre los 7 magníficos:** Apple, Microsoft, Alphabet, Amazon, NVIDIA, Meta y Tesla.
- Lo que Joan añade en `config/radar.yaml` (hoy AMD, Celsius y e.l.f.).
- **Todo lo que tiene en cartera:** Trade Republic, la NVIDIA de eToro, Bitcoin, Ethereum y Coeur Mining (entra solo, de `dashboard/data.json`).
- **Su lista de TradingView** («Watchlist»): el agente la lee en cada ejecución.
- **El S&P 500** como referencia del mercado.

## Las 25 preguntas de WIT y cómo las responde el radar
**Dato** = lo mide el radar con datos de Yahoo, con su fecha. **Opinión** = una línea del agente, marcada como opinión (se renueva como mucho cada 30 días o tras resultados, 3 empresas por ejecución). **Tú** = lo decide Joan; el radar le da el dato que ayuda.

### Bloque 1. Entender el negocio
| # | Pregunta | Cómo la responde el radar |
| --- | --- | --- |
| 1 | ¿Qué hace exactamente esta empresa? A qué se dedica, qué vende y cómo gana dinero. | Opinión: una línea con el negocio. |
| 2 | ¿Seguirá existiendo dentro de 20 años? ¿Por qué? | Opinión. |
| 3 | ¿Quién la dirige? CEO, experiencia, cuánto lleva, ¿buen gestor? | Opinión, junto al negocio. |

### Bloque 2. Ventajas competitivas (economic moat)
| # | Pregunta | Cómo la responde el radar |
| --- | --- | --- |
| 4 | ¿Quiénes son sus competidores y qué la diferencia? | Opinión + la lista de competidores de `config/radar.yaml` (sirve también para comparar el PER). |
| 5 | ¿Tiene una ventaja competitiva duradera? Tecnología, marca, escala, costes de cambio o posición dominante. | Opinión + el margen bruto como pista (un margen alto suele indicar poder de precio). |
| 6 | ¿Qué tendría que ocurrir para que perdiera esa ventaja? ¿Un competidor mejor? ¿Una tecnología nueva? ¿Un cambio de las leyes? | Opinión. |

### Bloque 3. Análisis fundamental
| # | Pregunta | Cómo la responde el radar |
| --- | --- | --- |
| 7 | ¿Crecen sus ingresos? En los últimos 3 años y en el último trimestre. | Dato: crecimiento anual a 3 años y del último trimestre frente al mismo del año anterior. |
| 8 | ¿Crecen sus beneficios y mejoran sus márgenes (operativo y neto)? | Dato: beneficio del último ejercicio frente al de hace 3 años y márgenes de entonces y de ahora. |
| 9 | ¿Gana o pierde clientes y contratos importantes? ¿Depende de uno o dos? ¿Gana cuota? | Opinión. |
| 10 | ¿Situación financiera? Deuda, efectivo, caja libre, ¿paga cómodamente? | Dato: caja, deuda, caja libre de 12 meses y en cuántos años pagaría la deuda neta. |
| 11 | ¿Cambios importantes en el equipo directivo? ¿Por qué? | Opinión (el agente lo comprueba en la web). |
| 12 | ¿Qué perspectivas da para los próximos trimestres? ¿Sube o baja previsiones? | Opinión (el agente lo comprueba en la web). |
| 13 | ¿Aumenta la presión competitiva? ¿Pierde cuota? | Opinión. |

### Bloque 4. Valoración
| # | Pregunta | Cómo la responde el radar |
| --- | --- | --- |
| 14 | ¿Cuál es su PER actual? | Dato: precio / beneficio de los 4 últimos trimestres. Con pérdidas, «no aplica». |
| 15 | ¿PER histórico? ¿Y frente a sus competidores? ¿Cotiza por encima o por debajo de su valoración habitual? | Dato: media de su PER al cierre de los últimos ejercicios (hasta 4) y PER de sus competidores. |
| 16 | ¿Qué crecimiento de beneficios necesita para justificar su valoración? ¿Son razonables las expectativas que descuenta el mercado? | Dato: cuánto tendría que crecer el beneficio cada año para que en 5 años su PER volviera a su media. |

### Bloque 5. Análisis técnico: ¿cuándo entrar?
| # | Pregunta | Cómo la responde el radar |
| --- | --- | --- |
| 17 | ¿Tendencia de largo plazo? Alcista, bajista o lateral. | Dato: alcista si el precio está sobre la media de 200 y la media sube; bajista si está debajo y la media baja; lateral en el resto. |
| 18 | ¿Dónde cotiza respecto a su media de 200? Precio, media y distancia. | Dato: los tres, con la distancia exacta en %. |
| 19 | ¿Está cerca de un soporte importante? ¿Coincide con la media de 200 o con mínimos anteriores? | Dato: el mínimo del último año más cercano por debajo del precio (donde aparecieron compradores) y dónde está la media de 200. |
| 20 | ¿Cuál sería tu precio de entrada? ¿Esperar a la media de 200 o comprar poco a poco? | Dato: su rango hoy en precio (de la media de 200 a +5 %). El precio lo elige él. |

### Bloque 6. Decisión final
| # | Pregunta | Cómo la responde el radar |
| --- | --- | --- |
| 21 | Tres razones principales para invertir. | Opinión. |
| 22 | Tres mayores riesgos. | Opinión. |
| 23 | ¿Qué tendría que ocurrir para que decidieras vender? ¿Qué invalidaría tu tesis? | Tú. Para Bitcoin, Ethereum y Coeur Mining (sin convicción) el radar enseña: tendencia (distancia a la media de 200, sesiones seguidas por debajo y si la media sube o baja), el negocio de Coeur por trimestre (ingresos, beneficio, caja y deuda) y el peso en la cartera. |
| 24 | ¿Qué porcentaje de tu cartera invertirías en esta empresa? | Tú. El radar enseña cuánto pesa hoy en tus acciones y en toda la cartera. |
| 25 | Después del análisis, ¿invertirías hoy? (Sí / Me gusta pero esperaría un precio mejor / Necesito investigar más / No cumple mis criterios) | Tú. |

## La nota: 5 apartados de 1 a 5 estrellas (sobre 25)
Igual que la conclusión de WIT («calidad del negocio, ventaja competitiva, solidez financiera, valoración actual y oportunidad de entrada»), pero con reglas fijas para que salga igual cada vez:

| Apartado | ★★★★★ | ★★★★ | ★★★ | ★★ | ★ |
| --- | --- | --- | --- | --- | --- |
| Calidad del negocio (ingresos, 3 años) | crecen ≥ 20 % al año | ≥ 10 % | ≥ 5 % | ≥ 0 % | bajan |
| Ventaja competitiva (margen bruto) | ≥ 60 % | ≥ 45 % | ≥ 30 % | ≥ 15 % | < 15 % |
| Solidez financiera | más caja que deuda (o igual) | deuda neta ≤ 1 año de caja libre | ≤ 3 años | más de 3 años | sin caja libre y más deuda que caja |
| Valoración (PER actual / su PER histórico) | ≤ 0,8 | ≤ 0,95 | ≤ 1,1 | ≤ 1,3 | más, o con pérdidas |
| Oportunidad de entrada (distancia a la media de 200) | de 0 a +5 %, los dos incluidos | de −5 % a 0 (sin llegar) | de −15 % a −5 % (sin llegar), o de más de +5 % a +10 % | por debajo de −15 %, o de más de +10 % a +20 % | más de +20 % |

- **Calidad** pierde una estrella si el margen operativo cae más de 3 puntos en esos 3 años o si tiene pérdidas.
- **Solidez** sin caja libre positiva: 2 estrellas si tiene más caja que deuda; si no, 1.
- **Valoración** sin PER histórico: se compara con la mediana de sus competidores.
- Si un apartado no tiene datos, la nota sale incompleta y lo dice («16/20, falta valoración»).
- WIT lo recuerda: **la puntuación es una herramienta de reflexión, no una fórmula automática para decidir una compra.**
- **Decisión final de WIT (invertir, esperar o descartar):** la toma Joan. El radar no la marca; le deja la nota, si cumple sus reglas y los datos.
- Bordes: «fundamentales que cumplen» pide deuda neta de **menos** de 3 años de caja libre y crecimiento **mayor** que 0 %; las estrellas usan «≤ 3 años» y «≥ 0 %». Con 3,0 años justos o un 0,0 % justo, la estrella cuenta pero la regla no se cumple.

## Técnica que también mira (de su borrador)
- **Distancia a la media de 200 sesiones:** su zona de compra está cerca de la media. Antes del 10/12 hablaba de un 3-5 % por encima como «cerca» (Microsoft +3 %, Amazon +4-5 %) y de esperar cuando está muy por encima (Apple +14 %, e.l.f. +43 %). Ahora su rango es de 0 a +5 % (arriba).
- **Media de 50 sesiones:** si el precio la cruza hacia arriba y la 50 se acerca a la 200, puede empezar una tendencia alcista (caso Celsius, diciembre de 2026). El radar enseña la distancia a la 50 en el detalle.
- **Caída desde el máximo del último año:** contexto para ver si «está barata» respecto a su historia reciente. Recuerda WIT: una acción que cae un 30 % no está necesariamente barata.

## Reparto del DCA
- Compra cada semana. El presupuesto del mes (o de la semana) se reparte en unas **5-6 partes**.
- **Importes redondos, en múltiplos de 50:** 100, 150, 250, 300… Nunca 269 ni 134,50. `python3 src/radar.py --repartir <€> --partes N --medias M` hace las cuentas; las «medias» son posiciones pequeñas a medio peso.
- **En el radar:** Joan elige cuánto va a invertir y el radar lo reparte entre los valores que cumplen sus reglas: en su rango = parte entera, por debajo de la media («tramos pequeños») = media parte, primero los de mejor nota. Si no llega a 50 por valor, entran los de mejor nota y el resto se listan.
- **Lo que queda del mes:** la inversión del presupuesto de ese mes (`data/presupuesto.json`) + lo vendido en el mes (rotación) − lo comprado en el mes, según los extractos importados, redondeado a 50. La cuenta exacta y su regla del 20-30 % de los ingresos van detrás de la «i». El radar no dice cuánto invertir hoy.
- **Rotación de capital:** lo que vende para rotar se recompra el mismo mes, aparte de la inversión normal. La inversión del presupuesto es **neta** (compras − ventas), así que el objetivo no se sube por la rotación.

## Recuerda (WIT Academy)
1. Si no entiendes el negocio, no inviertas.
2. Una gran empresa no siempre es una gran inversión a cualquier precio.
3. Una acción que cae un 30 % no está necesariamente barata.
4. Analiza primero el negocio, después su valoración y finalmente la gráfica.
5. La convicción se construye con conocimiento, no con emociones.

Fuente: «WIT Academy — Cuestionario de análisis de empresas: 25 preguntas que debes responder antes de invertir» (texto de Joan, diciembre de 2026). Decisiones y porqués: [decisions.md](../sdd/decisions.md). Spec del radar: [radar-inversiones](../sdd/specs/radar-inversiones.md).
