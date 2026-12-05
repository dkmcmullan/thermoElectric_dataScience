# Work Summary: EIA Thermoelectric Water Use vs. Efficiency (2014–2024)

Running log of decisions, findings and open questions. Kept up to date as we go, to feed the 2–3 page report and the 10–15 min presentation.

**Presentation date: December 8** (per the rubric's schedule).

---

## 0. Roadmap (as of Dec 5)
**GRAIN CHANGED (Dec 5, Davis's decision):** one row = one plant's **cycle block** (CC vs steam) in one month, not a whole plant-month. Reason: mixed plants (e.g. Barry) blend a CC block and a steam block with very different heat rates (Barry Jan: CC 6.75, steam 11.74 MMBtu/MWh). Water can be split too: only 27 of 1,879 cooling systems serve both cycle types (flag/exclude those). Prime mover itself is too fine (CT and CA share one cooling system). Cycle: CT/CA/CS → CC, ST → steam. Join key: Plant Id + cycle + Month. `ccShare` no longer needed. Names: `...BlockMonth` replaces `...PlantMonth`; per-block `primaryFuel` (fuel group with most MMBtu over the year).
Target table `plantMonth`: Plant | Month | State | cooling type | water type | Netgen | Elec_MMBtu | withdrawal | consumption | intake temp → heat rate (MMBtu/MWh) and water intensity (gal/MWh).
1. genFuel → genFuelPlantMonth ✓ (Dec 5): genFuelThermal 89,772 rows → genFuelSteam (ST/CT/CA/CS) 47,376 → genFuelPlantMonth 17,064 rows, 1,422 plants. Check: Barry (3) Jan heat rate 7.25 (CA alone 0.1, CT alone 10.1).
1b. Plant traits (Dec 5, revised after Davis's point): **monthly `ccShare`** (CC share of that month's Netgen) is the model feature, since heat rate is monthly and a CC block that is off makes the plant a steam plant that month (CA cannot run without its CT). Monthly vs annual differs (>0.1) for only 18 mixed plants / 91 plant-months; 19 label flips. 35 plant-months have monthly ccShare outside [0,1] due to negative Netgen → handle with negative-gen rule. Annual traits (`ccShareAnnual`, `primaryFuel`, `plantType`) computed per plant over the full year from genFuelSteam, merged onto genFuelPlantMonth (many_to_one): `ccShare` (share of Netgen from CT/CA/CS), `primaryFuel` (fuel group with most MMBtu: gas/coal/nuclear/other), `plantType` (= primaryFuel + CC if ccShare ≥ 0.5 else steam). 744 pure steam, 527 pure CC, 24 mixed plants; 88.5% of plants >90% one fuel group. Counts: gas CC 533, other steam 323, gas steam 274, coal steam 224, nuclear steam 54, other CC 13, coal CC 1. 122 plants with zero 2024 Netgen have ccShare NaN.
1c. CHP flag kept (Dec 5): `isCHP` per block-month = any row 'Y'. 490 of 1,451 blocks; no block switches status mid-year. Audit of every genFuel step: docs/genFuel_pipeline_audit.md. Glossary: docs/glossary.md.
2. detail (in progress) → label cycle per row → each cooling system's cycle set → de-duplicate to plant × cooling system × month (82,896 → 22,548 rows) → sum water to block-month → block traits.
   - Verified: within plant × cooling system × month, withdrawal, consumption, cooling type, water type, water source are always identical (0 exceptions), so de-duplication is safe.
   - Cooling systems: 1,313 steam-only, 536 CC-only, 27 shared (24 CC+steam, 3 CC+other), 3 other.
   - Pending decisions: (a) the 27 shared systems (suggest exclude those blocks); (b) 41 of 991 blocks have >1 cooling type (dominant by withdrawal vs "mixed"); (c) missing water: among operating systems, 64% have both values, 29% neither, 979 withdrawal-only, 108 consumption-only; 49 have consumption > withdrawal. Plain sums undercount blocks with a partially missing system. Barry CC (U6C/U7C) reports consumption but no withdrawal, in both Detail and 8D.
   - Davis (Dec 5): keep shared systems → relabel cycle 'shared' for the 21 affected plants on both sides (9 run the whole plant on one system). Multi-type blocks → 'mixed' (agreed: labeling by withdrawal would hide towers, since once-through withdraws far more).
   - Missing-water diagnosis (operating systems): 'neither' 4,384 = 2,507 with no cooling type + 1,096 dry cooling + others; 75% logged 0 hours in service. Withdrawal-only 979 = 842 ON + 77 RC (once-through consumption is 0 in ~49% of reported cases). Consumption-only 108 = all towers (RI 84, RN 24) → withdrawal truly missing.
   - 'No 923 cooling type' (2,507 operating-system rows, 98 plants): EIA-860 lists wet cooling for them (1,416 RI, 600 ON, 204 RN…; 360 nuclear rows) and hours are blank → systems exist but didn't file monthly water data → **missing, not zero**.
   - **Agreed rules (Dec 5):** DC none → 0; ON/OC missing consumption → 0 (stated assumption); unreported wet systems → NaN; towers with consumption but no withdrawal (108) → NaN; block NaN if any operating system NaN. Agreed: rows that are off (0 hours or status ≠ OP) AND report nothing are dropped. Rows with 0 hours that DO report water are kept (882). Consumption-only rows are kept with withdrawal NaN so the block withdrawal becomes NaN (deleting rows would undercount the block). Excluded: 9 systems, 6 plants, 84 block-months, 1.2% of steam-cycle generation; all towers, 7 of 9 at gas CC blocks.
   - Cooling type = 923 code, fallback to 860 Cooling Type 1 code (93% agree when both exist).
   - Result (prototype): 6,980 off rows dropped → 15,568 cooling-system-months → detailBlockMonth 9,143 rows (RI 4,635, ON 1,809, DC 840, RC 574, RN 455, mixed 422, OC 240, RF 96, HRI 72). Test merge with genFuel: 8,864 block-months, 7,276 usable (withdrawal present, Netgen > 0).
   - tableCleanup whitespace fix committed by Claude at Davis's request (regex \s+ → ' ').
   - Shared handling: detailClean gets `cycle` (np.select); sharedPlants = plants where a cooling system has >1 cycle (21); relabel 'shared' on both sides. genFuel → 17,316 rows (10,584 steam, 6,492 CC, 240 shared). 2 Detail plants cycle 'other' (GT/solar cooling only) drop at merge.
   - (superseded) Proposed rules: DC none → 0; 0 hours none → 0; ON/OC missing consumption → 0 (stated assumption); towers missing withdrawal → NaN; block value NaN if any operating system still NaN.
   - Bug: tableCleanup leaves double spaces (8D 'Withdrawal Volume  (million gallons)'). Fix with str.replace(r'\s+', ' ', regex=True).
3. Merge (Dec 5): genFuelBlockMonth ⟷ detailBlockMonth on Plant Id/Plant Code + cycle + Month, validate one_to_one. Outer-merge diagnostic: both 8,864 (3,027 TWh; 7,276 with withdrawal and Netgen > 0); genFuel-only 8,452 (718 plants, 166 TWh = 5%, steam plants without cooling data); detail-only 279 (24 plants, incl. 2 'other'-cycle plants). Proposed: keep 'both' as `blockMonth`.
3b. coolTemp ✓ (added by Claude at Davis's request, commit 5667877): intakeTempAvg (mean across systems) and intakeTempMax per block-month, left-merged onto detailBlockMonth; 0 °F placeholders → NaN (48). 4,775 of 9,143 water block-months; 4,569 blockMonth rows with efficiency + temp; range 29–105 °F, median 67. Original plan: Map 8D cooling system → cycle via detailClean (99% of 8D rows match), mean intake avg temp per block-month, LEFT merge. Coverage: 4,638 of 8,698 block-months (4,537 with efficiency). Some 0 °F values look like missing. Plan: Month as season variable for full sample; intake temp for the subset.
   - Davis's metric choices in code: column `thermalEfficiency`; water intensities in **gal/kWh** (×1e3), i.e. 1/1000 of the usual gal/MWh. Intentional: audience is a chemistry-department data science class (gallons and kWh are familiar).
4. Merge one-to-one → plantMonth
4. Metric change (Dec 5, Davis): use **thermal efficiency** = Netgen × 3.412 / Elec_MMBtu (1 MWh = 3.412 MMBtu) instead of heat rate (more familiar to audience). Merge done inner (Davis's call): blockMonth 8,864 rows.
5. Final cleaning (AGREED Dec 5): (1) drop Netgen < 0 (132) and NaN (34) → 8,698 rows; (2) **keep CHP, flagged** (Davis: don't drop data for possible bias; decide in analysis; show efficiency with/without CHP as a robustness check). CHP medians look impossible (other steam 65%, gas shared 80%), likely because the CHP elec/heat fuel split is estimated, not measured (EIA's exact method not yet confirmed); (3) **keep startup/low-output months** (compare with/without in analysis); zero denominators → metric NaN via .where (266 off months, 40 fuel-but-no-gen months); no negative Elec_MMBtu exists; (4) impossible water (consumption > withdrawal or < 0) moved to the detail processing at cooling-system level (Davis): 56 system-months, 28 plants → W and C set NaN so the block becomes NaN; (5) keep water tails, analyze on log scale. Result: 8,698 block-months; efficiency 8,432; withdrawal intensity 7,232; consumption intensity 7,239; no infinities. **Preprocessing complete.**
6. Analysis: EDA plots; baseline (cooling-type means); model (+ heat rate, fuel, month/temp) with validation; GT/IC zero-water comparison
Schedule: Sat preprocessing · Sun analysis · Mon figures/report/slides · Tue AM rehearse · Tue Dec 8 present.

## Multi-year data, 2014–2024 (Dec 5, 4:30 PM ET)
- Davis added the 2014–2023 EIA files under `data/raw/<year>/`. Claude renamed them all to one pattern: `cooling_detail_<year>.xlsx`, `eia923_sched2_5_<year>.xlsx`, `eia923_sched8_<year>.xlsx`.
- Format check: Detail and Schedule 8D are identical to 2024 in every year. Page 1 differs only in columns we never use: 2014–2021 have 'AER Fuel Type Code' instead of 'MER Fuel Type Code', and 2014–2017 also lack 'Balancing Authority Code' and 'Respondent Frequency'.
- `notebooks/buildBlockMonth.py`: the preprocessing notebook copied cell by cell, comments included, into `buildBlockMonth(year)`. The only changes are year-based file paths and a new `year` column. `buildAllYears()` loops over the year folders and stacks the results. Running `python buildBlockMonth.py` writes `data/processed/blockMonth_allYears.csv` (gitignored) in about 6.5 minutes.
- Result: **102,646 block-months × 18 columns** across 924 plants, and 666 of those plants appear in all 11 years. Every year passes every assert. 2024 reproduces the notebook exactly (8,698 rows).
- Trends: rows fall from 10,169 (2014) to 8,698 (2024) and plants from 866 to 731, mostly coal retirements. Gas CC median efficiency rises from 46.1% to 47.1%; coal steam falls from 32.0% to 30.8%. Intake-temperature coverage drops from 6,426 to 4,631 rows.
- `sharedPlants` and `primaryFuel` are worked out within each year, so a plant's cycle or fuel label can change between years (for example, after a coal-to-gas conversion).
- Validation is now possible out of time, for example training on 2014–2022 and testing on 2023–2024, alongside grouping by plant.

## Handoff: preprocessing complete (Dec 5, 3 PM ET)
- Notebook `notebooks/dataMergingAndPreProcessing.ipynb` runs top to bottom (verified at commit 143d829).
- Final table `blockMonth`: **8,698 rows × 17 columns**, one row per plant × cycle block (CC / steam / shared) × month. Columns: Plant Id, cycle, Month, Netgen, Elec_MMBtu, primaryFuel, isCHP, withdrawal, consumption (million gal), coolType, waterType, state, thermalEfficiency (8,432 non-null), withdrawalIntensity and consumptionIntensity (gal/kWh; 7,232 / 7,239), intakeTempAvg / intakeTempMax (°F; 4,631).
- No negative Netgen, no negative efficiency, no infinities, no duplicate keys.
- Kept with flags for the analysis to decide: CHP blocks (efficiency looks inflated), low-output/startup months. Planned robustness checks: with/without CHP, with/without low-output months.
- Still available for later: `genFuelThermal` (GT/IC zero-water comparison group), `genFuelMonthly` (all prime movers, for state system intensity), `genFuelRaw` (NERC region, balancing authority, sector).
- Next thread: analysis (EDA plots on log scale for water, baseline = cooling-type/plant-type means, model with efficiency, fuel, cycle, month/intake temp, validation, GT/IC comparison).

## 1. Research question (draft)
How does water use (withdrawal and consumption, gal/MWh) at US thermoelectric plants relate to thermal efficiency (heat rate), fuel type and cooling technology in 2024?
- *Bonus, later:* do water-stressed states choose water-saving cooling, and what efficiency penalty does that bring?

## 2. Data
| File | What it is | Grain |
|---|---|---|
| Cooling_Boiler_Generator_Data_Detail_2024 | Core table: generation, fuel MMBtu, water withdrawal/consumption, cooling type, water source | generator × boiler × cooling system × month, 82,896 rows |
| EIA-923 Sched 2–5 | Generation & fuel by plant/prime mover/fuel; boiler fuel; generator net gen; fuel receipts; plant frame | mostly plant × prime mover × fuel, months as **wide** columns |
| EIA-923 Sched 8 | 8D cooling: monthly flow rates, volumes, **intake/discharge temps**; 8A–C byproducts, emissions controls | plant × cooling ID × month (8D) |
| EIA-923 Sched 6–7 | Annual source & disposition (station use, sales) | plant × year |

## 3. Data facts checked so far (Dec 4)
- Detail table: 924 plants, 456 utilities. **Every plant has exactly one Utility ID**, so Plant Code alone identifies a plant; Utility ID is a consistency check, not extra information.
- Rows per plant-month: median 4, max 180 (one row per generator/boiler/cooling combination).
- **Double-counting trap:** water volume is repeated on every row that shares a cooling system. In all 6,378 cooling-system-months with more than one row, the value is identical. Summing water naively over rows would overcount.
- Blank cells are stored as a single space `' '`, and 923 files use `'.'` for missing. Both must become real NaN.
- Missing share (Detail): net gen from steam turbines 65%, total fuel MMBtu 23%, water withdrawal 35%, water consumption 39%. Some of this is structural (e.g. combined-cycle units report gen in other columns), not truly missing.
- Technology mix (rows): NG combined cycle 49k, coal steam 16.5k, NG steam 9.9k, biomass 2.4k, nuclear 1.6k.

## 4. Decisions (agreed with Davis)
- **Workflow (Dec 4):** private GitHub repo `dkmcmullan/thermoElectric_dataScience`, notebooks-first. Davis writes all notebook code; Claude explains, reviews and suggests.
- **Join key (Dec 4):** Plant ID (+ month). Utility ID kept only as a consistency check, since each plant has exactly one utility.
- **Grain (Dec 4):** one row = one plant in one month. Why: heat rate (MMBtu/MWh) and water intensity (gal/MWh) both need fuel, generation and water at the same level, and plant-month avoids having to guess how to split generation across cooling systems. Consequence: water must be de-duplicated to one value per cooling system per month *before* summing to the plant. Plants with mixed cooling types need a flag.
- **Sheets loaded (Dec 4):** Detail; EIA-923 Page 1 Generation and Fuel (main source for plant-month net gen + fuel MMBtu → heat rate, since Detail's steam-turbine gen column is ~65% blank); 8D Cooling System Information (intake temps). Left out for now: Puerto Rico sheets (EIA flags as incomplete), Energy Storage, Stocks, Fuel Receipts, Sched 6–7, 8A–C.
- **Page 1 headers (Dec 4):** read with the lower header row only; the prefixes (Quantity, Elec_Quantity, MMBtuPer_Unit, Tot_MMBtu, Elec_MMBtu, Netgen) keep all 97 names unique (asserted in code). Prefix meanings documented from the sheet's File Layout tab.
- **Efficiency metric (Dec 4):** heat rate = `Elec_MMBtu / Netgen` (MMBtu/MWh), not `Tot_MMBtu`. Tot_MMBtu includes fuel for useful thermal output at CHP plants, which would make them look falsely inefficient. *Assumption to state in report:* we rely on EIA's reported split of CHP fuel between electricity and heat.
- _Pending:_ wide→long reshape of months (pd.melt), header rows for other sheets, missing-value and unit handling.

### Findings from the Page 1 reshape walkthrough (Dec 4, example: Barry, plant 3)
- Combined-cycle plants split across CT (fuel) and CA (steam half, ~1/3 of MWh, almost no fuel); must be summed for a sensible heat rate.
- Negative net generation occurs (idle units drawing station power, e.g. Barry coal ST Feb −4,538 MWh). Needs a rule before computing heat rate.
- Plant Id 99999 = "State-Fuel Level Increment" (268 rows, state-level estimates), not a real plant → drop.

### Page 1 reshape done (Dec 4)
- Dropped plant 99999 (state-level estimates, 268 rows) and plant 8825 (no operator/state, all zeros). Filled Nuclear Unit Id NaN→0 (pivot drops NaN index rows).
- ID columns (unique per wide row, asserted): Plant Id, Operator Id, Plant State, CHP flag, Nuclear Unit Id, Prime Mover, Fuel Code. Without Nuclear Unit Id 40 rows collide; without CHP flag 15 more (plants that changed CHP status mid-year).
- melt (24 month columns: Netgen, Elec_MMBtu) → split label into measure + month → month name→number → `pivot` (not pivot_table: pivot errors on duplicates instead of silently averaging). Result: 212,340 rows = 17,695 × 12.
- ~3,590 rows have NaN in both measures (the empty CHP-status duplicate rows).

### Join checks (Dec 4)
- 795 of 924 Detail plants appear in Page 1. The other 129 are absent from the raw Page 1 too; they are retired/planned/standby plants with zero fuel and zero water in Detail → safe to drop.
- Utility ID (Detail) = Operator Id (Page 1) for all 795 matched plants. 0 mismatches.
- 2024 totals at matched plants by prime mover (TWh / million MMBtu): ST 1,575/16,658; CT 902/9,213; CA 477/599; CS 96/669; GT 35/374; IC, CP, PV, HY, BA ~0–1.
- Note: EIA reports notional (fossil-equivalent) MMBtu for PV/hydro, not real fuel.

### Prime movers & two intensity metrics (Dec 5)
- **Decision:** plant-month table keeps steam-cycle prime movers only: ST, CT, CA, CS (steam units + both halves of combined cycle). Drops simple-cycle GT, IC engines, PV, hydro, batteries.
- Why: fuel, generation and cooling water then describe the same machinery. Dropping CT would make combined cycle look impossibly efficient (CA burns ~no fuel).
- Davis's point: excluding wind/solar changes how arid states look. Resolved as **two metrics**: (1) technology intensity = gal per MWh of thermal gen (current focus); (2) system intensity = gal per MWh of all state generation, from unfiltered Page 1 (later, for water-stress bonus). Wind/solar farms are separate plants not in the Detail table anyway (PV at matched plants = 0.3 TWh).
- Quick unverified numbers (consumption, gal/MWh thermal vs all gen): NM 487 vs 219; CO 367 vs 186; NV 63 vs 34; CA 118 vs 47; AZ 471 vs 383; FL 264 vs 222. Candidate slide.

### DataFrame naming convention (Dec 5)
`source` + `Stage`, where the stage names the grain. Sources: `detail` (Cooling/Boiler/Generator Detail), `genFuel` (923 Page 1), `coolTemp` (923 Sched 8D). Stages: Raw → Clean → Long → Monthly → Thermal → PlantMonth; final merged table `plantMonth`. Rules: never reuse a name for a different grain; never modify `Raw`. Merge only after each source is at plant-month (a merge before aggregating is many-to-many: Barry Jan 5 × 19 = 95 rows; 267k rows overall).

### GT/IC decision (Dec 5, agreed)
- Davis: GT/IC are thermal engines; excluding them for using no water seems wrong.
- Counterpoints: CC is included because CT+CA share one steam cycle and condenser; a co-located GT shares nothing with the steam unit's cooling. Adding GT MWh would dilute water/MWh and blend heat rates. 910 of 1,090 GT plants (131 of 166 TWh) and 1,457 of 1,493 IC plants are not in the Detail table (no cooling system).
- Rough 2024 heat rates (MMBtu/MWh): standalone GT ≈ 9.5 (zero water), ST ≈ 10.6, combined cycle (CT+CA) ≈ 7.1. → GT/IC as a **zero-water comparison group / baseline** (rubric needs a baseline).
- **Decided:** `genFuelThermal` keeps all 6 movers (minus GEO/SUN/WH/PUR fuels); `genFuelSteamCycle` = ST/CT/CA/CS for the plant-month water merge.
- Also noticed: 176 plants with CA (combined-cycle steam) are not in the Detail table. Check whether EIA's cooling reporting has a size threshold (limitation to state).

## 5. Open questions
- How to handle negative or near-zero net generation in heat rate?
- What does EIA-923 add that the Detail table lacks? Candidates: 8D intake temperatures (season/heat effect), plant-level net gen to cross-check, balancing authority.
- Generation-weight state comparisons.
- Plant lat/long (EIA-860) for plant-level water stress, later.

## 6. Earlier quick findings (from project_notes.md, unverified)
Consumption/withdrawal ratio by state: NM 96%, UT 93%, AZ 48%, CO 30%, NV 10% vs. TX 2.4%, CA 1.9%, IL 1.9%, FL 1.7%. Southwest dominated by recirculating towers; NV 7 of 14 plants dry-cooled. Not generation-weighted; CA skewed by coastal saline water.

## 7. Report / presentation mapping (rubric)
- Problem & Data (4): sections 1–3
- Methods (6): join + cleaning decisions (section 4) with stated assumptions
- Results & Metrics vs. baseline (6 / 10 in talk): TBD — need a baseline (e.g. predict water intensity by cooling-type mean only)
- Code (30): clean, documented, reproducible; validation and baseline
