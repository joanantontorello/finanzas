---
author: joanantontorello
branch: main
status: done
---
# Colchón en el fondo mundial

## Intent

Joan decide (19/12/2026) que su colchón es el fondo mundial (Vanguard FTSE All-World, unos 7.750 €): no se toca nunca y
crece poco a poco. El efectivo en cuentas deja de ser el colchón (objetivo antiguo: 5.000-7.000 €). El dashboard sigue
ese colchón con el valor del fondo, que se actualiza en cada importación, y enseña si una caída lo deja por debajo del
objetivo. En el mismo turno, Joan mueve la meta «Setup despacho» del 31/12/2026 al 31/03/2027.

## Scope

Dentro:
- Una meta puede seguir el valor de mercado de una posición de la cartera (fondo, acción o cripto): «Progreso: Valor de …»,
  además del saldo de una cuenta o de todas.
- `data/presupuesto.json`: meta «Colchón · fondo mundial (FTSE All-World)», 7.000 € y sin fecha, que sigue al fondo;
  «Setup despacho» al 31/03/2027.
- Mapa de objetivos (`wiki/index.md`): objetivo 2 y tabla de KPIs.

Fuera:
- La tarjeta «Colchón» (`colchonTile`): no se enseña desde el rediseño del presupuesto del 21/11/2026 y no se recupera.
- El radar y las reglas de inversión: el fondo sigue en el radar y comprar más no cambia nada.
- Avisos nuevos (por ejemplo, un mínimo de efectivo) y la skill `cierre-finanzas`.

## Checklist

- [x] 1. Metas que siguen el valor de una posición de la cartera. Prueba: con los datos reales, «Progreso» ofrece «Valor de Vanguard FTSE All-World» y la meta toma su valor (hasta el objetivo); las metas que siguen cuentas dan lo mismo que antes.
- [x] 2. Presupuesto: meta del colchón enlazada al fondo y «Setup despacho» al 31/03/2027. Prueba: `data/presupuesto.json` se lee bien y la copia que despliega `report.py` es igual.
- [x] 3. Mapa de objetivos con la decisión. Prueba: `wiki/index.md`, objetivo 2 y KPI «Colchón».
- [x] 4. Publicado y visto. Prueba: en la web publicada, «Presupuesto» enseña la meta del colchón con el valor del fondo y el despacho al 31/03/2027.

## Evidence

- 1: `node --check` de todo el JavaScript de la página: OK. Con `dashboard/data.json` real y la función de antes (copia previa al cambio) frente a la nueva: las metas de cuenta, `total` y manual dan exactamente lo mismo (4 de 4). La meta con `pos:IE00BK5BQT80` toma 7.000 € (su objetivo) con el texto «valor de Vanguard FTSE All-World (7.751 € a 19/12)»; una posición que no existe vuelve a progreso manual; una segunda meta sobre el mismo fondo recibe lo que sobra (751,26 €); el desplegable ofrece «Valor de Vanguard FTSE All-World», «Valor de Amundi MSCI Emerging Markets», «Valor de NVIDIA»… Falta verlo pintado (tarea 4).
- 2: `data/presupuesto.json` conserva su formato (cargar y volver a escribir da el mismo texto); metas: «Setup despacho» al 2027-03-31 y «Colchón · fondo mundial (FTSE All-World)», 7.000 €, `fuente: pos:IE00BK5BQT80`. `report.py` sin errores y 0 pendientes; `cmp` → `dashboard/presupuesto.json` idéntico. Suite de tests: OK.
- 3: `wiki/index.md`: objetivo 2 (colchón = fondo mundial, decidido el 19/12/2026) y fila «Colchón» en la tabla de KPIs; «Efectivo en cuentas» pasa a «lo del día a día».
- Riesgo: `rsc risk` con los ficheros de este cambio → nivel 1, un revisor (el nivel 2 de `rsc risk` sin rutas sale solo por `.claude/rsc-bootstrap.mjs`, que no es de este cambio).
- Revisión (contexto limpio, corrección): sin bloqueantes. Con los datos reales probó los casos límite (sin patrimonio, `diario` vacío, posición vendida o a 0, ISIN fuera de `ACTIVOS`, fecha vacía, dos metas sobre el mismo fondo), el orden de carga de `ACTIVOS`, que nada más lee `m.fuente` (`report.py` copia el fichero tal cual y `radar.py` solo lee `versiones`) y que el guardado en GitHub conserva `pos:`. Hallazgos:
  1. si el fondo desaparece del informe, la meta vuelve a progreso manual, igual que con una cuenta → se deja así;
  2. con dos metas sobre el mismo fondo, la primera no avisaba del reparto → arreglado («…va a la siguiente meta que lo sigue»);
  3. pregunta: `colchonTile` no se llama desde ningún sitio → a propósito, ver «Fuera» en Scope.
- Tras la revisión: `node --check` OK; las metas de cuenta dan lo mismo que antes; con el `presupuesto.json` real, el despacho queda manual y el colchón da 7.000 € («valor de Vanguard FTSE All-World (7.751 € a 19/12)»); con dos metas sobre el fondo, 7.000 € y 751,26 €, con los dos avisos.

- 4: publicado en Vercel (producción, 19/12/2026, «Ready») y visto en Chrome, en «Presupuesto» → «Metas de ahorro» (el presupuesto se lee de GitHub con el token): «Setup despacho» 0 € de 1.200 €, fecha 31/03/2027, «400 € al mes · 3 meses», progreso manual; «Colchón · fondo mundial (FTSE All-World)» 7.000 € de 7.000 €, 100 %, «Conseguida», progreso «Valor de Vanguard FTSE All-World», y su «i» dice «Meta conseguida. Progreso automático: valor de Vanguard FTSE All-World…».

## Next

Hecho (19/12/2026). Si Joan quiere otra cifra para el colchón, se cambia en «Objetivo» de la meta, desde el dashboard.
