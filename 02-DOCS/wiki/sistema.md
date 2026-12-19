# Cómo funciona el sistema

Todo local y gratis: SQLite + Python + un dashboard estático en Vercel. Joan no quiere pagar Airtable ni n8n para lo personal.

## Piezas
| Pieza | Dónde |
|---|---|
| Base de datos | `data/finanzas.db` (tabla `movimientos`; `mio` = importe × participación; `compensar` = ½ Kate) |
| Importador y clasificador | `src/ingest.py` + reglas en `config/reglas.yaml` (aprende reglas `auto_*` de las correcciones del dashboard) |
| Informe | `src/report.py` → `dashboard/data.json`, `data/movimientos.csv`, `data/resumen.csv` |
| Estados financieros | `src/estados.py`: cuenta de resultados, flujo de caja y balance (anual, trimestral y mensual) |
| Cartera | `src/cartera.py`: posiciones de las operaciones, precios de Yahoo (`config/activos.yaml`, ISIN → ticker) ajustados al «Extracto del patrimonio neto» de Trade Republic |
| Radar de inversiones | `src/radar.py` (+ `radar_reglas.py` y `radar_datos.py`) + `config/radar.yaml` → `data/radar.json` y `dashboard/radar.json` (pestaña «Radar»). Alertas de TradingView: `src/radar_alertas.py` (las del radar se llaman «Radar · …») |
| Dashboard | `dashboard/index.html` (una sola página). Vistas: Dashboard, Patrimonio, Estados financieros, Presupuesto, Inversiones, Radar, Estado de cuentas, Movimientos, Pendientes y Categorías |
| Guardado desde el dashboard | `api/github.js` (función de Vercel con `GITHUB_TOKEN`) escribe `data/overrides.json`, `data/presupuesto.json` y `data/categorias.json` en GitHub |

## Cuentas (`config/cuentas.yaml`)
- **Trade Republic:** la principal (sueldo, inversiones, plan de ahorro, tarjeta del día a día). Extracto en PDF y CSV.
- **Conjunta TR con Kate:** desde el 11/12/2026, la conjunta está en Trade Republic (da intereses cada mes). Cuenta al 50 %. Alquiler de 1.200 € (600 € de Joan). Sus PDF son iguales que los de la cuenta personal salvo el IBAN (acaba en 4411) y los dos titulares: el ingest compara el IBAN y no deja meter uno en la otra.
- **Revolut** (personal) y **Conjunta** (Revolut con Kate, de junio a diciembre de 2026): a 0 y de reserva desde diciembre de 2026. Se quedan en el dashboard con su histórico.
- **BBVA:** autónomo (cuota TGSS, plazos de Hacienda). Aviso si el saldo baja de 300 € o de lo que se carga en los próximos 31 días.
- **Ajustes:** movimientos manuales de `config/ajustes.yaml`. Cada mes neto a cero, con su compensación.

## Reglas que importan
- Reembolso resta del gasto, no es ingreso. Traspaso y aportación de Kate quedan fuera de las métricas. La inversión no es gasto.
- **Préstamos:** el dinero que le dejan no es ingreso. Va como Traspaso con nota «préstamo de <Persona>:», cuenta como pasivo («Dinero recibido a devolver») y baja al devolverlo. Detalle en la skill.
- **Deuda con Hacienda:** `config/deudas.yaml`, plazo a plazo. Los cargos se marcan solos como Deuda Hacienda.
- **Presupuesto** (`data/presupuesto.json`): versiones con `desde` y `solo` (vale solo para un mes). La inversión objetivo es **neta**. «Disponible» y «Para ahorrar» del mes en curso cuentan los cargos programados que faltan (autónomos, plazos) y el sueldo previsto si aún no ha entrado.
- **Categorías** en dos niveles (`data/categorias.json`): grupos (esencial / no esencial / impuestos / otros) y subcategorías. Joan las edita desde el dashboard.

## Radar de inversiones
- **Qué revisa:** los 7 magníficos siempre, su lista «Watchlist» de TradingView (`data/watchlist_tv.json`), todo lo que tiene en cartera y el S&P 500 como referencia. Las listas de colores de TradingView no entran (TTWO está en la roja).
- **Sus reglas** (`config/radar.yaml` → `reglas`): cumple si está de 0 a +5 % sobre la media de 200 con fundamentales que cumplen; por debajo de la media, solo con fundamentales que cumplen y en tramos pequeños. Nota: las 5 estrellas de WIT, sobre 25. Checklist: [inversiones/checklist.md](inversiones/checklist.md).
- **Datos:** Yahoo (precios y cuentas), solo con tickers; si no responde, copia de como mucho 10 días (`data/radar_cache.json`, no se versiona). Opiniones del agente con sus fuentes en `data/radar_opiniones.json`.
- **Sin convicción (pregunta 23):** Bitcoin, Ethereum y Coeur van aparte (tendencia, negocio de Coeur y peso). No entran en «cumplen», en el reparto ni en las alertas.
- **Lo que queda del mes:** inversión del presupuesto + ventas − compras del mes según los extractos de Trade Republic, en múltiplos de 50. El reparto es una cuenta, no un consejo.
- **Alertas de TradingView:** solo acciones con fundamentales que cumplen y por encima de su rango, a la media de 200 + 5 %. Saltan una vez; se cambian si el nivel se mueve más de un 1,5 %, se ponen de nuevo antes de caducar y se quitan cuando ya no tocan (si a un valor le faltan datos ese día, la suya se queda). Manda la lista de TradingView: las del radar se llaman «Radar · …» y son las únicas que se tocan, así que no pongas ese nombre a las tuyas. A TradingView va el símbolo, el precio y un texto sin importes ni enlaces.
- **Nunca** dice qué comprar ni qué vender: ordena y aplica sus reglas; decide Joan.
- **Pruebas:** `python3 -m unittest discover -s tests`.

## Publicar
`python3 src/report.py` → commit con gitmoji → `git -C /Users/juanan/finanzas push` (comando suelto) → `vercel --prod --yes`. Antes de publicar un cambio del dashboard, pruébalo en la vista previa local «finanzas-dashboard» (puerto 8765) y comprueba el JavaScript con `node --check`.

## Tareas programadas
- `cierre-finanzas-mensual`: días 1 y 5 a las 9:00. Si hay extractos, hace el cierre; si no, recuerda la checklist por Telegram.
- `radar-inversiones`: lunes y jueves a las 17:30. Pone al día la lista de TradingView y 3 opiniones, ejecuta el radar, ajusta las alertas, publica el dashboard y manda el resumen por Telegram. Si el ordenador está apagado a esa hora, se ejecuta al abrir la app.
