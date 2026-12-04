# Thermoelectric Water Use vs. Efficiency (EIA 2024)

Class data-science final project. Question: how does cooling-water use at US thermoelectric plants relate to thermal efficiency, fuel and cooling technology?

## Layout
- `data/raw/` – original EIA files, unchanged (see table below)
- `data/processed/` – outputs of the notebooks (not committed; regenerate by running the notebooks)
- `notebooks/` – analysis, run in numbered order
- `work_summary.md` – running log of decisions, findings and open questions

## Raw data (EIA, 2024 final)
| File | Source |
|---|---|
| `cooling_detail_2024.xlsx` | EIA Cooling/Boiler/Generator Data Detail, 2024 |
| `eia923_sched2_5_2024.xlsx` | EIA-923 Schedules 2–5 (generation & fuel) |
| `eia923_sched8_2024.xlsx` | EIA-923 Schedule 8 (environmental, incl. 8D cooling) |
| `eia923_sched6_7_2024.xlsx` | EIA-923 Schedules 6–7 (source & disposition) |
