# Finanzas personales

Sistema de seguimiento de finanzas personales de Joan Anton. Todo local y gratis: SQLite + Python + dashboard estático en Vercel.

- `inbox/` → deja aquí los extractos (revolut_*.csv, conjunta_*.csv, traderepublic_*.pdf, bbva_*.xlsx). No se versiona.
- `src/ingest.py` → importa y clasifica (reglas en `config/reglas.yaml`).
- `src/report.py` → genera `dashboard/data.json` y `data/movimientos.csv`.
- `dashboard/` → página estática (index.html + data.json).
- `docs/CHECKLIST.md` → el cierre mensual paso a paso.
- Proyecto de Claude Code con el arnés rsc: abre las sesiones de finanzas en esta carpeta. Contexto en `CLAUDE.md`, objetivos y KPIs en `02-DOCS/wiki/index.md`, cómo funciona en `02-DOCS/wiki/sistema.md`.
- Skill `.claude/skills/cierre-finanzas` ("cierra el mes", "importa los extractos").
- Radar de inversiones: `config/radar.yaml` + `python3 src/radar.py` → pestaña «Radar» del dashboard (`dashboard/radar.json`); alertas de TradingView con `src/radar_alertas.py`; checklist en `02-DOCS/wiki/inversiones/checklist.md`. Pruebas: `python3 -m unittest discover -s tests`.

```bash
python3 src/ingest.py            # importa inbox/
python3 src/ingest.py --pendientes
python3 src/ingest.py set 123 Gasto OCIO
python3 src/report.py
python3 src/radar.py              # radar de inversiones (lunes y jueves lo hace la tarea programada)
```
