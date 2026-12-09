# Checklist de compra de Joan (borrador, 09/12/2026)

La usa el radar (`python3 src/radar.py`) para dar los números de cada acción. **No es una recomendación:** el agente aplica estas reglas y hace las cuentas, y Joan decide y compra.

## Radar
- **Siempre los 7 magníficos:** Apple, Microsoft, Alphabet, Amazon, NVIDIA, Meta y Tesla.
- Además, lo que Joan añade (`config/radar.yaml`) y lo que ya tiene en cartera.

## Técnica (lo que mira hoy)
- **Distancia a la media de 200 sesiones:** su zona de compra está cerca de la media. Joan habla de un 3-5 % por encima como «cerca» (Microsoft +3 %, Amazon +4-5 %). Muy por encima es esperar (Apple +14 %, e.l.f. +43 %). → **Umbral exacto: por definir con Joan.**
- **Media de 50 sesiones:** si el precio la cruza hacia arriba y la 50 se acerca a la 200, puede empezar una tendencia alcista (caso Celsius, diciembre de 2026).
- **Caída desde el máximo del último año:** contexto para ver si «está barata» respecto a su historia reciente.

## Fundamentales (por definir con Joan)
Qué mira y con qué umbrales. Por ejemplo: crecimiento de ingresos, márgenes, flujo de caja libre, deuda y valoración frente a su histórico. Cuando estén definidos, el agente los comprueba con datos oficiales y marca qué cumple cada acción.

## Reparto del DCA
- Compra cada semana. El presupuesto del mes (o de la semana) se reparte en unas **5-6 partes**.
- **Importes redondos, en múltiplos de 50:** 100, 150, 250, 300… Nunca 269 ni 134,50. `python3 src/radar.py --repartir <€> --partes N --medias M` hace las cuentas; las «medias» son posiciones pequeñas a medio peso.
- **Concentración:** que ninguna acción pese demasiado. NVIDIA ya es el 41 % de sus acciones (06/12/2026). → **Límite por acción: por definir con Joan.**
- **Rotación de capital:** lo que vende para rotar se recompra el mismo mes, aparte de la inversión normal. La inversión del presupuesto es **neta** (compras − ventas), así que el objetivo no se sube por la rotación.
