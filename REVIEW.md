# REVIEW.md — cómo se revisa este proyecto

Empieza el resumen con el recuento: «N hallazgos: X graves, Y menores».

## Qué es un fallo aquí
- **Dinero que sale fuera:** una llamada a Yahoo, TradingView, Telegram u otro servicio que lleve importes, posiciones, saldos o algo que no sea un ticker (constitución, regla 9). Telegram solo lleva lo que Joan aprobó.
- **Consejo disfrazado:** un texto que diga «compra X» o «vende X» como orden, o un importe que no sea múltiplo de 50 (regla 10).
- **Cuentas mal:** mezclar euros y dólares, porcentajes con el signo cambiado, división por cero o un valor sin datos que tumba la ejecución entera (regla 4).
- **Dashboard roto:** JavaScript que no pasa `node --check` o una vista que deja la página en blanco.
- **Letra pequeña o bordes:** texto secundario a la vista en vez de detrás de una «i»; destacar con bordes en vez de rellenos (reglas 12 y 13).
- **Movimientos borrados** o `data/categorias.json` cambiado sin avisar (regla 11).

## Qué no se revisa
Ficheros generados: `dashboard/data.json`, `data/precios.json`, `data/radar.json`, `dashboard/radar.json`, `data/movimientos.csv`, `data/resumen.csv`, `data/finanzas.db` e `inbox/`.

## Límite de detalles menores
Como mucho 3 por revisión; el resto se descarta.

## Siempre con una persona
`api/github.js` (escribe en GitHub con token), `CLAUDE.md`, `.claude/settings*.json` y las tareas programadas. Esta lista solo informa: para que `rsc risk` lo haga cumplir hay que añadir esas rutas en `.rsc/sello-config.json` (`risk.raise`).
