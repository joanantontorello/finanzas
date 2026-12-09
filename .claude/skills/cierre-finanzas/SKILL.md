---
name: cierre-finanzas
description: Cierre mensual de las finanzas personales de Joan Anton (proyecto ~/finanzas). Importa los extractos que haya en ~/finanzas/inbox (Revolut, cuenta conjunta, Trade Republic PDF, BBVA xlsx), los clasifica con las reglas, resuelve los pendientes con Joan, regenera el dashboard, hace commit y despliega en Vercel. Úsala cuando Joan diga "cierra el mes", "cierre de finanzas", "importa los extractos", "actualiza el dashboard de finanzas", "revisa los pendientes de finanzas", o cuando la tarea programada mensual lo pida.
---

# Cierre mensual de finanzas personales

Proyecto: `/Users/juanan/finanzas`. Base de datos SQLite en `data/finanzas.db`, reglas en `config/reglas.yaml`,
contexto, objetivos y KPIs en `CLAUDE.md` y `02-DOCS/wiki/index.md`, categorías en `data/categorias.json` (Joan las edita desde el dashboard, apartado Categorías, y se guardan en GitHub: haz `git pull` antes del cierre), cuentas en `config/cuentas.yaml`, dashboard estático en `dashboard/`.

## Procedimiento

0. **Traer las correcciones del dashboard:** `git -C /Users/juanan/finanzas pull --no-rebase --no-edit` (usa siempre la forma `git -C /Users/juanan/finanzas ...` para push, pull y fetch: es la que tiene permiso). Joan corrige categorías desde el dashboard y
   eso se guarda en `data/overrides.json` en GitHub; `ingest.py` las aplica solo (también `python3 src/ingest.py --overrides`)
   y **aprende**: por cada corrección crea una regla `auto_*` en la sección "aprendidas" de `config/reglas.yaml` si ningún
   movimiento revisado la contradice. Revisa esa sección en cada cierre: si una regla aprendida es demasiado genérica
   (p. ej. solo "WWW.AMAZON"), afínala o bórrala.
   Los movimientos manuales (p. ej. mitad del alquiler de junio) están en `config/ajustes.yaml`. El presupuesto vive en `data/presupuesto.json` (editable desde el dashboard y en GitHub;
   `report.py` lo copia a `dashboard/`): `versiones` = [{nombre, desde 'AAAA-MM', solo? (limitado a ese mes), grupos, subs, inversion_mensual, inv_subs,
   ingreso_mensual}], cada una vale desde su mes hasta la siguiente (una `solo` vale solo para su mes); `metas` y `colchon_objetivo` son globales.
   Al comparar un mes con su presupuesto, usa la versión que le toca a ese mes.
   Las deudas con calendario (fraccionamientos de Hacienda) están en `config/deudas.yaml`: si Joan pasa una nueva, añádela
   plazo a plazo y comprueba que la suma coincide con el total del documento. Sus cargos entran por BBVA como IMPUESTOS. En el resumen del cierre compara cada bloque con su presupuesto.
1. **Comprobar la bandeja de entrada.** `ls -la ~/finanzas/inbox`. Los ficheros deben llamarse con prefijo de cuenta:
   `revolut_*.csv`, `conjunta_*.csv`, `traderepublic_*.pdf`, `bbva_*.xlsx`. Si Joan deja un fichero con el nombre
   original del banco, renómbralo tú (Revolut exporta `account-statement_...csv`; la conjunta tiene el mismo formato,
   distínguela porque los movimientos son "Transfer from JOAN ANTON" y "Payment from KATERYNA"; Trade Republic exporta
   `statement.pdf`; BBVA exporta `...Últimos movimientos.xlsx`).
   Si falta alguna cuenta para el mes que se cierra, díselo a Joan antes de seguir, con la instrucción de export de `config/cuentas.yaml`.
   **Pide también el «Extracto del patrimonio neto» de Trade Republic** (PDF de la app, a fecha del último día del mes o lo
   más cerca posible; el nombre da igual, se reconoce por el contenido). Es la referencia del valor de mercado de la cartera:
   el ingest lo guarda en `data/cartera_tr.json` y `src/cartera.py` ajusta los precios diarios (Yahoo) para cuadrar con él.
   Si el report avisa de descuadres de unidades con fecha anterior al último extracto de movimientos importado, revísalo
   (venta o canje no registrado: los canjes van en `_canjes` de `config/activos.yaml`). Un ISIN nuevo se busca solo en Yahoo
   y se añade a `config/activos.yaml`: comprueba que el ticker es el bueno.
2. **Importar:** `cd ~/finanzas && python3 src/ingest.py`. Es idempotente (usa hash por movimiento), se puede repetir.
   Comprueba que cada fichero cubre el mes completo (fecha_min .. fecha_max en la salida).
3. **Resolver pendientes:** `python3 src/ingest.py --pendientes`. Para cada uno:
   - Si lo puedes deducir con seguridad por el concepto, clasifícalo y **añade una regla** en `config/reglas.yaml` para
     que el mes que viene salga solo. Luego `python3 src/ingest.py --reclasificar`.
   - Si no, pregúntaselo a Joan en un solo mensaje con toda la lista (fecha, importe, concepto). Con su respuesta,
     usa `python3 src/ingest.py set ID TIPO CATEGORIA [AMBITO] [NOTA]` o añade reglas. No inventes categorías.
4. **Cuadre:** compara el saldo final de cada extracto con el último saldo en base (`python3 src/report.py` imprime
   los saldos en `dashboard/data.json` → `cuentas`). Si un fichero se solapa con el anterior, el hash evita duplicados;
   si hay un hueco de fechas entre exports, avisa a Joan.
5. **Regenerar y publicar:** `python3 src/report.py` (genera `dashboard/data.json` y `data/movimientos.csv`).
   Luego `git add -A && git commit -m "📊 Cierre AAAA-MM"` (el arnés rsc exige gitmoji al principio del mensaje), `git -C /Users/juanan/finanzas push` y `vercel --prod --yes` desde `~/finanzas`
   (o deja que el push despliegue si el proyecto está conectado a GitHub).
6. **Espejo en Drive:** sube el contenido de `data/resumen.csv` (resumen mes × categoría + pendientes, ~4 KB) con el
   conector de Drive (`create_file`, contentMimeType text/csv, se convierte en Google Sheet) a la carpeta "Finanzas"
   (id `1NA9EJie0wwMA6GTUeo9ir7l4FR1Q6xAg`) con el título "Finanzas · Resumen AAAA", y manda a la papelera la versión
   anterior (`trash_file`). El conector no puede editar celdas de una hoja existente, por eso se recrea. No subas el
   CSV completo de movimientos: pesa demasiado para el conector; el detalle vive en el dashboard.
7. **Mover los extractos procesados** de `inbox/` a `inbox/procesados/`.
8. **Resumen a Joan** (en el chat, y por Telegram si lo lanzó la tarea programada). **Lo primero, el aviso de saldo**: si
   `report.py` imprime «⚠ Saldo BBVA … AÑADE AL MENOS X €» (saldo por debajo del mínimo de `config/cuentas.yaml` o de los
   cargos de los próximos 31 días: plazos de Hacienda, autónomos, gestoría), díselo arriba del todo con la cifra. Luego: ingresos, gasto neto, ahorro y
   tasa del mes cerrado, top 3 categorías, comparación con la media del año, pendientes que quedan, y la URL del dashboard.
   **Sé proactivo:** di qué KPI de `02-DOCS/wiki/index.md` se aleja del objetivo (ingresos, efectivo 5-7k, inversión, concentración,
   flujo de caja, deuda) y propón una acción concreta. Actualiza la tabla de KPIs de ese archivo con las cifras nuevas.

## Criterios de clasificación

Estructura en dos niveles (`data/categorias.json`): GRUPO (esencial / no esencial / impuestos / fuera del %) y SUBCATEGORÍA. Los movimientos y las
reglas guardan la subcategoría; el grupo sale de la estructura. Aparte, cada movimiento lleva la etiqueta Personal / Trabajo
(independiente del grupo: la Deuda Hacienda está en Préstamos y deudas pero es Trabajo) y la de ½ Kate.

- **Traspaso entre cuentas** y **Aportación de Kate** a la conjunta: fuera de ingresos y gastos.
- **Reembolsos**: Bizums de amigos, devoluciones, Kate te devuelve algo. Restan del gasto. Si el reembolso es de un gasto
  concreto (el móvil de Pol), ponle la subcategoría de ese gasto para que netee dentro de su grupo.
- **Compras para un amigo que luego te las paga** (p. ej. algo de Amazon para que ponga una reseña) y gastos de grupo que
  adelanta Joan (la esquiada), o compras que alguien hace con su tarjeta por error y le devuelve (su madre, Amazon 14,24 €):
  la compra y el Bizum de vuelta van como Traspaso, fuera de métricas (ni gasto ni reembolso).
- **Préstamos (dinero que hay que devolver)**: el dinero que le dejan a Joan (Kate, su madre) no es ingreso: Traspaso con nota que
  empiece por «préstamo de <Persona>:» y cuenta como pasivo «Dinero recibido a devolver» del balance (src/estados.py `acreedor()`,
  desglose por persona). Lo que devuelve lleva la misma nota y baja la deuda. Si la devolución es de algo que Joan quiso contar como gasto al
  pagarlo (los 625 del primer curso de WIT), esa parte es Gasto/Mentoría y cursos con la nota; si una transferencia mezcla deuda y gasto,
  la transferencia va como Traspaso con la nota y en ajustes.yaml un par −X Mentoría y cursos + X Traspaso SIN la nota.
- **Efectivo recibido** (regalos): Ingreso/Otros ingresos + compensación Traspaso en ajustes.yaml; cuando Joan dice en qué lo gastó,
  los gastos en su subcategoría + compensación Traspaso (el efectivo no pasa por ninguna cuenta).
- **Trade Republic, PDF y CSV**: el PDF puede acabar un día antes que el CSV (`transactions_*.csv`). Lo posterior al último PDF se mete
  desde el CSV con el saldo encadenado (último saldo del PDF + importe + comisión + impuestos, en orden de hora) para que el PDF de la
  semana siguiente lo salte por fecha + importe + saldo. Comprueba después que no hay duplicados.
- **Conjunta** al 50 %. **Alquiler** (Grupo Nautante) siempre al 50 %: 600 € de Joan al mes desde abril 2026.
- **Transferencias a Kate**: Ajustes con Kate (grupo Otros, fuera del porcentaje de fugas).
- **Impuestos** (grupo propio, `esencial: "impuestos"`, fuera de esencial / no esencial; Trabajo): Cuota de autónomos (TGSS),
  IRPF e IVA trimestral (AEAT) y Deuda Hacienda (plazos). **Empresa** (Trabajo): Gestoría (Jaime Carrasco, FNMT),
  Herramientas de trabajo (Anthropic, Claude, ChatGPT, Miro, Replit, Loom, GoDaddy, la silla Hbada).
- **Deuda Hacienda**: los plazos de `config/deudas.yaml` se detectan solos (importe exacto ±7 días).
- **Transporte**: billetes de tren y avión siempre aquí (Trenes y AVE, Vuelos), también los de un viaje. MPASS de hasta 2 € = BiciMAD (regla `bicimad_mpass`). Viajes es solo
  alojamiento, gastos en destino y actividades.
- **Restaurantes** solo en Ocio y vida social. Hábitos diarios = Café, Açaí y brunch, Comida a domicilio.
- **Formación** es gasto (Mentoría y cursos, Libros, Mastermind, Aprender Ruso: italki y Russian in Context, regla `idiomas`). Inversiones = solo activos: ETF, acciones, cripto, inmuebles.
- **Suscripciones** personales por tipo (Streaming de vídeo, Música, Almacenamiento, Apps). YouTube Premium e iCloud con
  etiqueta Trabajo.
- **Supermercado** = súper; **Imprevistos** = lo que no encaja (lo pequeño sin regla va ahí solo, lo grande queda pendiente).
- **Efectivo**: si Joan dice en qué gastó efectivo, ajuste en `config/ajustes.yaml` de -X a esa subcategoría y +X a Efectivo.
- **eToro**: lo que se envía a eToro es Traspaso (regla `etoro`); cada compra dentro de eToro la dice Joan y va en
  `config/ajustes.yaml` como par Inversión (concepto `Buy trade ISIN NOMBRE, quantity: N`, sin la palabra eToro para que el
  dashboard muestre el valor) + compensación Traspaso. `src/cartera.py` no cuenta esas unidades al cuadrar con el extracto de TR.
- **Valores nuevos en inversiones:** si aparece un ISIN que no está en `ACTIVOS` de `dashboard/index.html` (nombre + dominio para el logo), añádelo para que la tabla de operaciones muestre su nombre y logo.
- Nunca borres movimientos: se corrigen con `set` o con reglas. No inventes subcategorías: si hace falta una, pregúntalo.

## Reglas de trabajo

- Referencia los movimientos por su `id` de la base, nunca por posición.
- No cambies `data/categorias.json` sin decírselo a Joan (el dashboard y las reglas dependen de los nombres). Las subcategorías
  quitadas o renombradas desde el dashboard quedan en `_mover` (vieja → nueva): el ingest pasa sus movimientos y lo que asignen
  las reglas a la nueva; si ves una regla de reglas.yaml que apunta a un nombre de `_mover`, actualízala al nombre nuevo.
- Los criterios de Joan mandan sobre estas notas; si te corrige, actualiza este fichero y las reglas.
