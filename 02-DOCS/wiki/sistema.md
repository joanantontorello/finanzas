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
| Radar de inversiones | `src/radar.py` + `config/radar.yaml` → `data/radar.json` |
| Dashboard | `dashboard/index.html` (una sola página). Vistas: Dashboard, Patrimonio, Estados financieros, Presupuesto, Inversiones, Estado de cuentas, Movimientos, Pendientes y Categorías |
| Guardado desde el dashboard | `api/github.js` (función de Vercel con `GITHUB_TOKEN`) escribe `data/overrides.json`, `data/presupuesto.json` y `data/categorias.json` en GitHub |

## Cuentas (`config/cuentas.yaml`)
- **Trade Republic:** la principal (sueldo, alquiler, inversiones, plan de ahorro). Extracto en PDF y CSV.
- **Revolut:** el día a día (las recargas desde la tarjeta de TR son traspasos).
- **Conjunta con Kate:** Revolut, cuenta al 50 %. Alquiler de 1.200 € (600 € de Joan).
- **BBVA:** autónomo (cuota TGSS, plazos de Hacienda). Aviso si el saldo baja de 300 € o de lo que se carga en los próximos 31 días.
- **Ajustes:** movimientos manuales de `config/ajustes.yaml`. Cada mes neto a cero, con su compensación.

## Reglas que importan
- Reembolso resta del gasto, no es ingreso. Traspaso y aportación de Kate quedan fuera de las métricas. La inversión no es gasto.
- **Préstamos:** el dinero que le dejan no es ingreso. Va como Traspaso con nota «préstamo de <Persona>:», cuenta como pasivo («Dinero recibido a devolver») y baja al devolverlo. Detalle en la skill.
- **Deuda con Hacienda:** `config/deudas.yaml`, plazo a plazo. Los cargos se marcan solos como Deuda Hacienda.
- **Presupuesto** (`data/presupuesto.json`): versiones con `desde` y `solo` (vale solo para un mes). La inversión objetivo es **neta**. «Disponible» y «Para ahorrar» del mes en curso cuentan los cargos programados que faltan (autónomos, plazos) y el sueldo previsto si aún no ha entrado.
- **Categorías** en dos niveles (`data/categorias.json`): grupos (esencial / no esencial / impuestos / otros) y subcategorías. Joan las edita desde el dashboard.

## Publicar
`python3 src/report.py` → commit con gitmoji → `git -C /Users/juanan/finanzas push` (comando suelto) → `vercel --prod --yes`. Antes de publicar un cambio del dashboard, pruébalo en la vista previa local «finanzas-dashboard» (puerto 8765) y comprueba el JavaScript con `node --check`.

## Tareas programadas
- `cierre-finanzas-mensual`: días 1 y 5 a las 9:00. Si hay extractos, hace el cierre; si no, recuerda la checklist por Telegram.
