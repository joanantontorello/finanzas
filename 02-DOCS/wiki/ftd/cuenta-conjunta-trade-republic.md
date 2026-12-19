---
author: joanantontorello
branch: main
status: done
---
# Cuenta conjunta de Trade Republic

## Intent

El 11/12/2026 Joan y Kate pasan la cuenta conjunta de Revolut a una cuenta conjunta nueva en Trade Republic (les da intereses cada mes).
Desde ahora Joan usa tres cuentas: su Trade Republic personal, BBVA para los impuestos y la conjunta de Trade Republic.
Las dos de Revolut (personal y conjunta) quedan a 0 y de reserva: no se quitan del dashboard.
Sin esta cuenta, la mitad de Joan de los gastos comunes (súper, alquiler) dejaría de verse.

## Scope

Dentro:
- La cuenta «Conjunta TR» al 50 %, como la conjunta de Revolut: su parte en gastos, saldo, balance y bloque de la conjunta del dashboard.
- Reconocer sus extractos (`conjuntatr_*.pdf`) y no confundirlos con los de la cuenta personal (los dos PDF de Trade Republic son iguales salvo el IBAN y los titulares).
- Que el «Extracto del patrimonio neto» de la conjunta (solo efectivo) no pise la foto de la cartera de Joan.
- Reglas para los traspasos entre las cuentas de Joan y la conjunta nueva, y para las aportaciones de Kate.

Fuera:
- Quitar Revolut del dashboard (Joan lo pidió así).
- Cambiar la lógica del gasto compartido o de la deuda con Kate.

## Checklist

- [x] 1. «Conjunta TR» en `config/cuentas.yaml` al 50 %, con el final del IBAN y de la cuenta de valores de cada cuenta de Trade Republic (`numeros`). Prueba: la importación usa participación 0,5 y el freno la reconoce.
- [x] 2. El programa lee `conjuntatr_*.pdf` como «Conjunta TR». Prueba: el extracto del 01–18/12 entra con 11 movimientos y saldo final 88,03 €.
- [x] 3. Freno: un extracto de Trade Republic con el IBAN de la otra cuenta no se importa. Prueba: un test que falla con el IBAN cambiado y pasa con el bueno.
- [x] 4. Freno: el patrimonio neto de la conjunta se salta y no toca `data/cartera_tr.json`. Prueba: la importación avisa y el fichero no cambia.
- [x] 5. Reglas de traspasos y aportaciones de Kate con la conjunta nueva. Prueba: ninguno de esos movimientos queda pendiente ni mal clasificado tras importar.
- [x] 6. Informe y dashboard: la conjunta de Trade Republic cuenta al 50 % en el saldo total, el balance, el bloque de la conjunta, el logo y la etiqueta «conjunta 50 %». Prueba: `report.py` sin errores, `data.json` con «Conjunta TR» y su mitad en el saldo total, y la página publicada la enseña.
- [x] 7. Procedimiento: cómo distinguir los PDF de las dos cuentas. Cambio de plan: la skill `cierre-finanzas` no se toca, porque cambiarla es nivel de riesgo 2 (arnés) y pide la cadena completa y la aprobación de Joan. La explicación va en `config/cuentas.yaml` (instrucción de export y `numeros`), `02-DOCS/wiki/sistema.md` e `index.md`, y el freno del ingest para el error. Prueba: el texto está en esos tres ficheros.
- [x] 8. `ingest.py set` recalcula la parte de Joan cuando el tipo cruza la línea de los traspasos, como al importar (salió al corregir la parte de la luz de Álvaro en la conjunta: sin esto contaba entera). Prueba: tests de `CorreccionAMano` y el movimiento #1912 con participación 0,5 tras el `set`.

## Evidence

- 1 y 2 (19/12/2026): `ingest.py` → «conjuntatr_2026-12-01_2026-12-18.pdf: Conjunta TR 11 filas, 11 nuevas (2026-12-11 .. 2026-12-18)». Último saldo en base 88,03 €, igual que el patrimonio neto de la conjunta a 19/12. Los gastos entran con participación 0,5.
- 3: `tests/test_cuentas_tr.py`, 8 tests OK; el de la otra cuenta lanza `ValueError` y el de su cuenta pasa. Con los PDF reales: el extracto de la conjunta → «Conjunta TR» (4411); el extracto y el patrimonio de la personal → «Trade Republic» (8711 y 8702). Suite completa: 120 tests OK.
- 4: `ingest.py` → «patrimonio_conjuntatr_2026-12-19.pdf: patrimonio neto de «Conjunta TR», no es tu cartera: no lo guardo». md5 de `data/cartera_tr.json` igual antes y después (4e323c88…).
- 5: tras `--reclasificar`, 0 pendientes. Traspasos entre conjuntas y con Joan → «Traspaso entre cuentas» (conj_a_conjunta_tr, ctr_desde_conjunta, ctr_from_joan, ctr_to_joan); aportación de Kate en la conjunta de Revolut → «Aportación de Kate». En la cuenta personal (simulado con el CSV, sin guardar) las salidas y entradas con la conjunta caen en tr_con_conjunta_tr.
- 6: `report.py` sin errores y 0 pendientes. `data.json` con los extractos de la semana: «Conjunta TR» con saldo 88,03; saldo total 3.351,45 = BBVA 500,04 + TR 2.807,40 + 88,03 × 0,5; bloque conjunta con saldo 88,03 y diciembre yo 690 / Kate 640 / gasto 1.262,67. Página publicada (Vercel, producción, 19/12/2026, vista en Chrome): «Estado de cuentas» enseña «Conjunta TR» con el logo de Trade Republic, 88,03 € y «Total (conjunta al 50 %)» 3.351,45 €; el bloque «Cuenta conjunta con Kate» da diciembre 690 / 640 / 1.263 y saldo 88,03; en «Movimientos» la fila de la conjunta TR (Simply Alcalá, 18/12) lleva la etiqueta «conjunta 50 %» y los regalos salen en «Regalos»; el balance del T4 da caja en bancos 3.351 € y patrimonio neto 17.269 €.
- 7: textos en `config/cuentas.yaml`, `02-DOCS/wiki/sistema.md` e `index.md`.
- Riesgo (`rsc risk` sobre el código, la configuración, los tests y la documentación): nivel 1, un revisor. Los datos de la importación semanal (`data/finanzas.db`) salen como «migrations» (nivel 2) solo por su ruta. Son los datos de la importación de cada semana, sin cambio de estructura, y el procedimiento los sube cada semana. No hay freno de subida activo (sello apagado). Queda anotado aquí.
- Revisión 1 (contexto limpio, corrección): sin bloqueantes, 5 hallazgos, todos aplicados:
  1. un PDF sin IBAN legible en una cuenta con `numeros` solo avisaba → ahora para; y un PDF de Trade Republic con el prefijo de la conjunta de Revolut (`conjunta_`) entraba con 0 movimientos sin aviso → ahora para porque el IBAN es de otra cuenta, y todo fichero con 0 movimientos avisa;
  2. un patrimonio neto con número ilegible o desconocido se guardaba como cartera → ahora solo se guarda el de la cuenta personal (`es_mi_cartera`);
  3. el saldo del bloque conjunta usaba «el último saldo del extracto» → ahora suma el saldo de cada conjunta calculado como en `cuentas` (apertura + movimientos);
  4. `Kate\b` captaba a cualquier «Kate …» → `Kate \(` (el formato de Trade Republic: «Kate (+34…)»);
  5. `SIMPLY` captaba cualquier «simply…» → `SIMPLY ALCALA`.
- Tras la revisión 1: `numero_tr` solo lee el IBAN de la cabecera de Trade Republic (va seguido de « BIC»), para que un IBAN escrito dentro de un movimiento de otro banco no pare la importación. Con los 27 PDF reales de `inbox/procesados/`: 9 extractos de TR → 8711, 5 patrimonios personales → 8702, los 2 de la conjunta → 4411, los 11 de Revolut y BBVA → ninguno.
- 8: `python3 -m unittest tests/test_cuentas_tr.py` → 18 tests OK (13 del freno y del patrimonio + 5 de `set`); suite completa OK. #1912 queda Reembolso «Electricidad», participación 0,5, revisado.
- Revisión 2 (contexto limpio, corrección) de los cambios posteriores a la revisión 1: sin bloqueantes. Comprobó el freno con todos los PDF reales en todas las combinaciones de prefijo (pasa con el suyo, para con los demás) y las reglas viejas contra las nuevas sobre toda la base (23 movimientos cambian, todos los esperados). Hallazgos y qué se hizo:
  1. (a arreglar) `set` perdía en una ida y vuelta gasto → traspaso → gasto la parte fijada por una regla (p. ej. el alquiler de julio, #1307, a 0,5) y dejaba `compensar` desfasado → ahora un traspaso cuenta siempre entero y sin compensar, y al dejar de serlo recupera la parte y la compensación de sus reglas (o la parte de su cuenta), igual que al importar;
  2. `ctr_a_kate` solo reconocía «Kateryna» → reconoce también «Kate (…)» y «Katusha», como en la cuenta personal;
  3. el comentario de El Corte Inglés no casaba con `max: 30` (incluye los 30 €) → comentario corregido;
  4. el `if __name__` del fichero de tests iba antes de la clase nueva → movido al final (lanzado a mano corren los 20);
  5. (pregunta) los PDF de Revolut personal y de la conjunta de Revolut no se distinguen (no traen el IBAN en la cabecera) → fuera de alcance: las dos están a 0 y de reserva;
  6. (pregunta) #1698, traspaso de noviembre con parte 0,5 (resto de datos antiguos) → normalizado a 1,0 con el `set` nuevo; las cifras del informe, iguales antes y después;
  7. (pregunta) Palacio de Hielo → la regla pasa a «Citas y pareja», como dijo Joan.
- Tras la revisión 2: los arreglos se comprobaron con tests (el caso del hallazgo 1 es ahora un test); no se hizo una tercera revisión. `python3 -m unittest tests/test_cuentas_tr.py` → 20 tests OK (y lanzado a mano, también 20); suite completa 132 OK; `--reclasificar` → 0 cambios; `report.py` sin errores y 0 pendientes.

## Next

Hecho (19/12/2026). En la próxima importación: comprobar que el recibo de Octopus de diciembre no rebota (se cobraba de la conjunta de Revolut, que está a 0) y que los PDF de las dos cuentas de Trade Republic entran cada uno en la suya.
