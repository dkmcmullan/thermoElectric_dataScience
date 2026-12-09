# Thermoelectric Water Use vs. Efficiency (EIA 2014-2024)
### Finished: December 2026

Class data-science final project. Question: how does cooling-water use at US thermoelectric plants relate to thermal efficiency, fuel and cooling technology?
Findings:
- water use and thermal efficiency are negatively correlated, but this is heavily coupled with cycle type (combined cycle, steam cycle, etc.)
- Preprocessed and cleaned pandas dataframe of thermoelectric data from 2014-2024. Roughly 103k data entries, one row corresponding to a generator-month (combined cycles summed to one row).

## Layout
- `data/raw/` – original EIA files, unchanged (see table below)
- `data/processed/` – outputs of the preprocessing notebook.  Go here for pre-processed EIA thermoelectric data from 2014-2024.
- `notebooks/` – analysis and preprocessing notebooks.  Labeled appropriately
- `work_summary.md` – running log of decisions, findings and open questions

## Raw data (EIA, 2014-2024 final)
| File | Source |
|---|---|
| `cooling_detail_2024.xlsx` | EIA Cooling/Boiler/Generator Data Detail, 2024 |
| `eia923_sched2_5_2024.xlsx` | EIA-923 Schedules 2–5 (generation & fuel) |
| `eia923_sched8_2024.xlsx` | EIA-923 Schedule 8 (environmental, incl. 8D cooling) |
| `eia923_sched6_7_2024.xlsx` | EIA-923 Schedules 6–7 (source & disposition) |

