# Finanzas personales · Joan Anton

Proyecto de las finanzas personales de Joan. El trabajo va en otras carpetas: Fidelio en `~/fidelio-ops` y su empresa en `~/Mi-empresa`, que puedes consultar para contexto de ingresos. Lo personal que no es dinero va en `~/vida-personal`.

- **Mapa, objetivos y KPIs:** `02-DOCS/wiki/index.md`. Léelo antes de responder sobre dinero. Cómo funciona el sistema: `02-DOCS/wiki/sistema.md`.
- **Importar extractos (cada semana) y cierre del mes:** skill `cierre-finanzas` (`.claude/skills/cierre-finanzas/SKILL.md`). Ahí están los criterios de clasificación: síguelos.
- **Inversiones:** el radar está en `config/radar.yaml` (los 7 magníficos siempre) y la checklist de Joan en `02-DOCS/wiki/inversiones/checklist.md`. Los números se sacan con `python3 src/radar.py`. No eres asesor financiero: no digas qué comprar. Da los datos, aplica sus reglas y haz las cuentas, siempre en importes redondos (múltiplos de 50).
- **Antes de tocar nada:** `git -C /Users/juanan/finanzas pull --no-rebase --no-edit` y `python3 src/ingest.py --overrides`. El dashboard guarda en GitHub las correcciones y el presupuesto.
- **Al acabar:** `python3 src/report.py`, commit con gitmoji, `git -C /Users/juanan/finanzas push` como comando suelto y `vercel --prod --yes`. Joan quiere que lo hagas tú, sin preguntar.
- **Nunca borres movimientos:** se corrigen con `python3 src/ingest.py set ID TIPO CATEGORIA [AMBITO] [NOTA]`, con reglas o con `config/ajustes.yaml`. No cambies `data/categorias.json` sin decírselo.
- **Sé proactivo:** en cada importación o consulta, di qué KPI se aleja de sus objetivos y propón una acción concreta.
- **Con Joan:** español, de tú, sin tecnicismos. En la interfaz, nada de letra pequeña (lo secundario va detrás de una «i») y diseño plano. Su dinero, su pareja y su salud no salen de aquí sin su OK; a Yahoo solo se mandan tickers.
