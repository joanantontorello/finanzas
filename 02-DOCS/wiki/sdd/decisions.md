# Decisiones (append-only)

Cada decisión importante, con fecha, opciones y porqué. La tarea en la que se tomó va entre corchetes.

- **2026-12-09 · [radar-inversiones] Método ASDD, no FTD.** Varias decisiones dependen unas de otras (zona de compra, peso, reparto, dónde se ve, cuándo corre) y hay un agente que corre solo dos veces por semana: hace falta una spec que se pueda comprobar y revisión en cada tarea.
- **2026-12-09 · [radar-inversiones] Datos de Yahoo; TradingView para lista, alertas y enlaces.** Opciones: TradingView (conector), Yahoo, SEC. Las medias de 50 y 200 de Yahoo y TradingView coinciden al céntimo (MSFT, NVDA, CDE, BTC, S&P 500). El conector de TradingView no da fundamentales (PER, ingresos, deuda) y tiene un cupo diario de consultas (a mitad tras 6 llamadas). Yahoo da precios y fundamentales anuales y trimestrales sin cupo y desde Python; su resumen con PER previsto está bloqueado (error 429). La SEC pide un email de contacto en cada llamada (no se manda sin el OK de Joan). A Yahoo solo viajan tickers.
- **2026-12-09 · [radar-inversiones] Constitución v1.0.0 provisional**, sacada de `CLAUDE.md`; Joan la confirma al aprobar la spec.
- **2026-12-10 · [radar-inversiones] El radar ordena y Joan decide.** Siempre enseña la distancia exacta a la media y los datos; «cumple tus reglas» solo ayuda a leer. Palabras de Joan: «que me facilite organizar la información… no que tome la decisión por mí».
- **2026-12-10 · [radar-inversiones] Zona de compra:** de 0 a +5 % sobre la media de 200; por debajo, solo con fundamentales que cumplen y en tramos pequeños. Opciones descartadas: −5/+5 %, 0/+3 %, 0/+5 % sin nada por debajo.
- **2026-12-10 · [radar-inversiones] Sin límite de peso por acción:** se enseña el peso en sus acciones y en la cartera. Descartadas: 10 % de la cartera, 20 % y 25 % de sus acciones.
- **2026-12-10 · [radar-inversiones] Pregunta 23 (Bitcoin, Ethereum, Coeur):** tendencia, negocio de Coeur y peso en la cartera.
- **2026-12-10 · [radar-inversiones] Nota:** 5 estrellas de WIT, sobre 25 (descartada: del 1 al 10).
- **2026-12-10 · [radar-inversiones] Cuánto invertir:** solo lo que queda del mes y en qué valores se cumplen sus reglas; cuándo y cuánto lo decide él (descartadas: lo del mes entre revisiones, una compra por semana).
- **2026-12-10 · [radar-inversiones] Dónde:** pestaña «Radar» del dashboard + Telegram con los valores que cumplen, lo que queda por invertir y el enlace (OK de Joan a mandar esa cifra por Telegram).
- **2026-12-10 · [radar-inversiones] Cuándo:** lunes y jueves a las 17:30 (Madrid).
- **2026-12-10 · [radar-inversiones] Alertas de TradingView:** solo para los valores con fundamentales que cumplen y que están por encima de su rango, a +5 % de su media; el radar ajusta el nivel en cada ejecución.
- **2026-12-10 · [radar-inversiones] Qué entra en «cumplen»:** acciones y fondos. Bitcoin, Ethereum y Coeur (pregunta 23), las criptos y los índices van aparte: no entran en el reparto ni en las alertas (T3).
- **2026-12-10 · [radar-inversiones] Alertas:** saltan una vez (`cross_down`) y el radar las vuelve a poner si el valor sigue por encima de su rango; se ponen de nuevo antes de caducar. Manda la lista de TradingView: las del radar se llaman «Radar · …» y son las únicas que toca (sin fichero propio que se pueda desincronizar). A TradingView no va el enlace al dashboard (T5).
