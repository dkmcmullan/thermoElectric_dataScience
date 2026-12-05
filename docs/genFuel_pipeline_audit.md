# genFuel pipeline audit (EIA-923 Page 1), Dec 5

For each step: **what it does**, **what it emphasizes**, **what it discards**, and the numbers. Numbers come from running the notebook as of Dec 5. TWh = net generation.

| # | Step → table | Rows | Net gen |
|---|---|---|---|
| 0 | load + `tableCleanup` → `genFuelRaw` | 17,964 | 4,309 TWh |
| 1 | drop 99999 and 8825 → `genFuelClean` | 17,695 | 4,299 TWh |
| 2 | melt → `genFuelLong` | 424,680 | — |
| 3 | split / month number / pivot → `genFuelMonthly` | 212,340 | 4,299 TWh |
| 4 | thermal filter → `genFuelThermal` | 89,772 | 3,375 TWh |
| 5 | steam-cycle filter → `genFuelSteam` | 47,376 | 3,193 TWh |
| 6 | group to block-month → `genFuelBlockMonth` | 17,412 (1,451 blocks, 1,422 plants) | 3,193 TWh |

---

## Step 0. Load and `tableCleanup` → `genFuelRaw`
- **Does:** reads the sheet with the lower header row (`header=5`), replaces `\n` in names, turns `''`, `' '`, `'.'` into NaN, and converts every all-numeric column to numbers.
- **Emphasizes:** correct types (84 numeric, 13 text columns). Asserts unique column names.
- **Discards:** nothing. The upper header row is redundant: its meaning lives in the prefixes, documented in the File Layout sheet.
- **Note:** the `'.'` → NaN change turns "not reported" into missing, not zero. Good.

## Step 1. Drop junk rows → `genFuelClean`
- **Does:** removes plant 99999 (268 rows, EIA's state-level estimates for small plants, 9.4 TWh) and plant 8825 (1 row, no operator or state, all zeros). Fills `Nuclear Unit Id` NaN → 0.
- **Emphasizes:** real, identifiable plants only.
- **Discards:** 9.4 TWh (0.2%) of estimated small-plant generation. It can't be tied to a plant, so it could never join to water data.
- **Kept:** `genFuelRaw` is untouched, so everything is recoverable.

## Step 2. melt → `genFuelLong`
- **Does:** keeps 7 ID columns (Plant Id, Operator Id, Plant State, CHP flag, Nuclear Unit Id, Prime Mover, Fuel Code) and stacks the 24 month columns (`Netgen`, `Elec_MMBtu`).
- **Emphasizes:** the two quantities heat rate needs: fuel burned **for electricity** and net generation.
- **Discards (66 columns):**
  - *Descriptive:* Plant Name, Operator Name, Census Region, NERC Region, Balancing Authority Code, NAICS Code, Sector Number and Name, MER Fuel Type Code, Respondent Frequency, Physical Unit Label, YEAR, Reserved.
  - *Physical fuel quantities* (tons, barrels, Mcf): `Quantity`, `Elec_Quantity`, `MMBtuPer_Unit` ×12 each. Not needed: MMBtu already converts them to energy.
  - *`Tot_MMBtu` ×12:* fuel including useful heat sold by CHP plants. Deliberately excluded (see the heat-rate decision). Fleet-wide, Tot is 35.9 vs Elec 33.4 billion MMBtu.
  - *Annual totals* (5 columns): just the sum of the months.
- **Recoverable if needed later:** NERC Region, Balancing Authority and Sector could matter for the water-stress bonus. They're still in `genFuelRaw` and can be joined back on Plant Id.

## Step 3. split, month number, pivot → `genFuelMonthly`
- **Does:** splits `"Netgen January"` into measure + month, turns month names into 1–12, and pivots so Netgen and Elec_MMBtu are side by side. One row = plant × CHP flag × nuclear unit × prime mover × fuel × month.
- **Emphasizes:** the monthly grain, so it can match the Detail table's `Month`.
- **Discards:** nothing. Validated: 17,695 × 12 rows, and **monthly Netgen sums exactly to the annual total column** (4,299,227,509 MWh both ways).

## Step 4. Thermal filter → `genFuelThermal`
- **Does:** keeps prime movers ST, CT, CA, CS, GT, IC. Drops fuel codes GEO, SUN, WH, PUR (972 rows, 15.2 TWh).
- **Emphasizes:** units that actually burn fuel (or split atoms), so `Elec_MMBtu` is real heat input.
- **Discards:** wind (450 TWh), hydro (243), PV (215), geothermal binary (5), fuel cells, batteries, pumped storage. Plus the 15.2 TWh of steam units with notional fuel (geothermal, solar thermal, waste heat, purchased steam).
- **Kept:** `genFuelMonthly` still has all of it, for the system-intensity metric later.

## Step 5. Steam-cycle filter → `genFuelSteam`
- **Does:** removes GT and IC (182 TWh).
- **Emphasizes:** units whose steam cycle needs cooling water, so fuel, generation and water describe the same machine.
- **Discards (from this path only):** simple-cycle gas turbines and engines. **Kept** in `genFuelThermal` as the zero-water comparison group / baseline.

## Step 6. Group to block-month → `genFuelBlockMonth`
- **Does:** labels cycle (CT/CA/CS → CC, ST → steam), sums Netgen and Elec_MMBtu by Plant Id + cycle + Month (`min_count=1`, so all-missing stays NaN), and attaches each block's annual `primaryFuel`.
- **Emphasizes:** each block as one machine, so heat rate = Elec_MMBtu / Netgen is physically meaningful (Barry Jan: CC 6.75, steam 11.74).
- **Discards (summed away):**
  - Prime mover detail within a block (CT vs CA). Intended: they are one cycle.
  - Fuel detail: replaced by the block's `primaryFuel` (88.5% of plants are >90% one fuel group).
  - Nuclear unit split: summed per plant. Fine.
  - Operator Id and Plant State: Operator Id was a check (0 mismatches). State will come from Detail.
  - ⚠️ **CHP flag: lost here, and probably shouldn't be.** 490 of 1,451 blocks are CHP at least part of the year. Their heat rate relies on EIA's fuel split between electricity and heat. Suggest keeping `isCHP` (any 'Y' in the block) as a feature.

## Resolved after merge (see work_summary.md, step 5)
- Grain became plant × cycle block × month (cycle: CC / steam / shared); `isCHP` kept.
- Netgen < 0 dropped; zero denominators give NaN metrics; CHP and low-output months kept with flags; efficiency = Netgen × 3.412 / Elec_MMBtu.
