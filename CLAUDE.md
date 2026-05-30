# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

OEE monitoring and intelligent scheduling system for industrial manufacturing (Schaeffler lean production context). Python-based, with Streamlit dashboard, OR-Tools constraint solving, and simulated production data.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Generate 30-day simulated production data (3 lines, 5 machines)
python data/generate_data.py

# Run OEE calculation engine standalone (generates data if missing)
python models/oee_engine.py

# Run scheduler comparison (greedy vs OR-Tools CP-SAT)
python models/scheduler.py

# Launch Streamlit dashboard
streamlit run app/dashboard.py
```

## Architecture

```
data/
  generate_data.py          # Production data simulator (ProductionRecord dataclass)
  production_data.csv       # Generated CSV (not in repo)

models/
  oee_engine.py             # OEECalculator: loads CSV, aggregates by equipment/line/date/shift/product
  scheduler.py              # Job-Shop scheduling: greedy fallback + OR-Tools CP-SAT

app/
  dashboard.py              # Streamlit dashboard (6 pages, dark industrial theme)
  models/realtime.py        # Real-time monitoring data simulator (EQUIPMENTS, get_realtime_data)
  data/industrial_datasets.py # SECOM / C-MAPSS synthetic data generator with CSV cache
```

### Data Flow

`generate_data.py` produces `production_data.csv` -> `OEECalculator` loads it -> dashboard reads via `@st.cache_data`.

`scheduler.py` is independent of the CSV; it takes `Job` objects with `Operation` lists and produces `ScheduleResult` time slots.

### Key Classes

- `ProductionRecord` (data/generate_data.py:46) — per-record OEE calculation with six losses
- `OEEResult` (models/oee_engine.py:12) — aggregated OEE with availability, performance, quality
- `OEECalculator` (models/oee_engine.py:29) — aggregation engine with `calc_by_*()` and `get_bottleneck()` / `get_six_losses()`
- `Job`, `Operation`, `ScheduleResult` (models/scheduler.py) — scheduling domain model
- `schedule_greedy()` — priority-sorted greedy allocation (fallback when OR-Tools unavailable)
- `schedule_with_ortools()` — CP-SAT minimizing makespan (10s time limit)

### Dashboard Pages

1. Real-time monitoring (status cards, alerts, trend)
2. OEE overview (equipment ranking, gauge)
3. Six losses analysis (availability/performance/quality breakdown)
4. Intelligent scheduling (greedy vs OR-Tools, Gantt chart)
5. Trend analysis (daily, shift, product)
6. Industrial datasets (SECOM, NASA C-MAPSS — synthetic data, cached to CSV)

## Language & Encoding

All UI text, CSV headers, data labels, and variable names are in **Chinese (Simplified)**. The codebase is bilingual (Chinese domain terms, English code). CSV files use `utf-8-sig` encoding.

## Dependencies

- `streamlit>=1.30.0` — dashboard
- `numpy` — numerical operations (used by industrial_datasets, realtime)
- `pandas>=2.0.0` — data manipulation
- `plotly>=5.18.0` — charting (plotly_dark template throughout)
- `ortools>=9.8.0` — constraint-based scheduling (graceful fallback if missing)

## Conventions

- OEE formula: `可用率(A) × 性能率(P) × 合格率(Q)` — all three components are weighted averages by planned time
- Six losses mapped to OEE components: equipment failure + changeover -> availability; stoppage + speed -> performance; defects + startup -> quality
- Scheduling base hour is 08:00; all time strings are `HH:MM` format
- Plotly charts use `plotly_dark` template with industrial color palette (`#00e5ff` cyan, `#ff1744` red, `#00e676` green, `#ffab00` amber)
- `sys.path.insert` in dashboard.py adds `models/` and `data/` to path at runtime

## Agent skills

### Issue tracker

GitHub Issues via `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Default labels: needs-triage, needs-info, ready-for-agent, ready-for-human, wontfix. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout — one `CONTEXT.md` + `docs/adr/` at repo root. See `docs/agents/domain.md`.
