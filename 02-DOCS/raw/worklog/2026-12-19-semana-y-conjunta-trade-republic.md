# 19/12/2026 · Semana del 07 al 19/12 y cuenta conjunta de Trade Republic

## Qué se hizo
- **Radar:** Broadcom, objetivo de inversión de diciembre; Oracle, apuntada para estudiarla (commits e703cdb y 2a8b8f5). NVIDIA no se compró.
- **Cuenta conjunta nueva:** Joan y Kate pasan la conjunta de Revolut a Trade Republic (abierta el 11/12/2026, da intereses cada mes). Se añade como «Conjunta TR» al 50 %, igual que la de Revolut. Las dos de Revolut (personal y conjunta) quedan a 0 y de reserva, con su histórico en el dashboard. Detalle y pruebas: `wiki/ftd/cuenta-conjunta-trade-republic.md`.
- **Freno nuevo en el ingest:** los PDF de las dos cuentas de Trade Republic son iguales salvo el IBAN y los titulares. El ingest lee el IBAN de la cabecera (o la cuenta de valores) y para si el fichero es de otra cuenta. El patrimonio neto de la conjunta solo trae su efectivo: no se guarda como cartera.
- **Importación de la semana:** Revolut, conjunta de Revolut, conjunta TR, BBVA, Trade Republic (PDF hasta el 18/12 + el BiciMAD del 19/12 desde el CSV, con el saldo que pondrá el PDF) y el patrimonio neto del 19/12. Todo cuadra: TR 2.807,40 € (= efectivo del patrimonio neto), conjunta TR 88,03 €, BBVA 500,04 €, Revolut y conjunta de Revolut a 0. 0 pendientes.

## Decisiones de Joan (19/12)
- Subcategoría nueva **«Regalos»** dentro de «Ocio y vida social» (regalos de Navidad para Kate: El Corte Inglés 105 € y Oysho 66,18 €).
- PayPal «RIC» 110 € = Russian in Context, 10 clases online de ruso → «Aprender Ruso» (regla nueva).
- Palacio de Hielo (conjunta) y la cena en Milwaukee del 14/12 → «Citas y pareja».
- Álvaro pagó 17,61 € de la luz (se quedó una semana): reembolso de la luz en la conjunta, donde se paga; a Joan le tocan 8,80 €.
- Ni efectivo ni eToro esta semana.

## Cambios de criterio
- El Corte Inglés solo es súper por debajo de 30 €; de 30 € para arriba se pregunta.
- Las devoluciones de Amazon del 08/12 (compras de su madre con su tarjeta por error) quedan fuera de métricas, igual que el resto de la cadena.
- `ingest.py set` recalcula la parte de Joan cuando un movimiento pasa de traspaso a otra cosa (o al revés), como al importar.

## Para la próxima importación
- Comprobar que el recibo de la luz de diciembre (Octopus, hacia el 19-21/12) no rebotó: la domiciliación estaba en la conjunta de Revolut, que está a 0. Joan debía pasarla a la conjunta TR.
- BBVA: antes del 20/01 hay que pasarle unos 300 € (plazos de Hacienda y autónomos de enero).
- Alquiler de enero: la conjunta TR necesita 1.200 € antes de la transferencia al casero (600 € cada uno).
