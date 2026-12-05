# Glossary

Sources: EIA-923 File Layout sheet (Page 7), the Cooling Detail table's own code labels, and standard power-plant terms.

## Organizations, forms and regions
| Term | Meaning |
|---|---|
| **EIA** | U.S. Energy Information Administration, which publishes all our data |
| **EIA-923** | Monthly "Power Plant Operations Report": generation, fuel, environmental data (our Page 1 and Schedule 8D) |
| **EIA-860** | Annual generator inventory: capacity, technology, **plant lat/long** (not loaded yet; needed for plant-level water stress) |
| **Page 1** | EIA-923 Schedules 2–5, "Generation and Fuel Data" sheet (our `genFuel`) |
| **Sched 8D** | EIA-923 Schedule 8, Part D: monthly cooling-system flows and temperatures (our `coolTemp`) |
| **NERC** | North American Electric Reliability Corporation; NERC Region = large grid reliability region |
| **BA (region)** | Balancing Authority: the entity balancing supply and demand in a grid area. ⚠️ Not the same as BA the prime mover (battery) |
| **NAICS** | North American Industry Classification System code (22 = utilities) |
| **IPP** | Independent Power Producer (a non-utility plant owner) |

## Units and metrics
| Term | Meaning |
|---|---|
| **MWh** | Megawatt-hour, electricity produced. **TWh** = 1,000,000 MWh |
| **MMBtu** | Million British thermal units, heat energy in fuel |
| **Netgen** | Net generation (MWh): gross output minus the plant's own use. Can be negative when idle |
| **Elec_MMBtu** | Fuel heat used *for electricity only* (our heat-rate numerator) |
| **Tot_MMBtu** | Fuel heat for electricity *plus* useful heat sold (CHP). Not used |
| **Heat rate** | Elec_MMBtu ÷ Netgen (MMBtu/MWh). **Lower = more efficient.** Efficiency ≈ 3.412 ÷ heat rate (e.g. 7.0 → 49%, 10.5 → 32%) |
| **Withdrawal** | Water taken in from a source (most is returned) |
| **Consumption** | Water withdrawn and *not* returned (mostly evaporated) |
| **Water intensity** | Gallons of water per MWh (withdrawal or consumption) |

## Prime movers (the machine turning the generator)
| Code | Meaning | In our analysis |
|---|---|---|
| **ST** | Steam Turbine (coal, gas, oil, biomass, nuclear; also geothermal/solar steam) | steam block |
| **CT** | Combined-Cycle Combustion (gas) Turbine part | CC block |
| **CA** | Combined-Cycle Steam part (runs on the CT's exhaust heat) | CC block |
| **CS** | Combined-Cycle Single-Shaft (gas + steam turbine on one generator) | CC block |
| **CC** | (our label) Combined cycle = CT + CA + CS. In the Detail table, also EIA's code for a combined-cycle total unit | — |
| **GT** | Simple-cycle Combustion (Gas) Turbine, "peaker"; no steam cycle, ~no water | zero-water comparison |
| **IC** | Internal Combustion engine (diesel, reciprocating) | zero-water comparison |
| **PV** | Photovoltaic solar | excluded |
| **WT / WS** | Wind Turbine, onshore / offshore | excluded |
| **HY** | Hydraulic turbine (hydro) | excluded |
| **PS** | Pumped Storage (hydro) | excluded |
| **BA** | Battery storage | excluded |
| **FC** | Fuel Cell | excluded |
| **BT** | Binary-cycle turbine (mostly geothermal) | excluded |
| **CP** | Concentrated Solar Power storage | excluded |
| **OT** | Other | excluded |

## Fuel codes (the ones that matter)
| Code | Meaning | Our group |
|---|---|---|
| **NG** | Natural Gas | gas |
| **NUC** | Nuclear (uranium) | nuclear |
| **BIT / SUB / LIG / ANT** | Bituminous / Subbituminous / Lignite / Anthracite coal | coal |
| **RC / WC** | Refined coal / Waste coal | coal |
| **SGC** | Coal-derived synthesis gas | coal |
| **DFO / RFO** | Distillate (diesel) / Residual (heavy) fuel oil | other |
| **PC** | Petroleum coke | other |
| **WDS / BLQ / AB / OBS** | Wood solids / Black liquor (paper mills) / Agricultural byproducts / Other biomass solids | other |
| **MSB / MSN** | Municipal solid waste, biogenic / non-biogenic | other |
| **OG / BFG / LFG** | Other gas / Blast-furnace gas / Landfill gas | other |
| **GEO / SUN / WH / PUR** | Geothermal / Solar thermal / Waste heat / Purchased steam: **no real fuel, excluded** | — |

## Cooling (Detail table)
| Code | Meaning |
|---|---|
| **ON** | Once-through, no cooling pond: river/lake/sea water passes through once. **Huge withdrawal, low consumption** |
| **OC** | Once-through with cooling pond |
| **RI** | Recirculating, Induced-draft cooling tower (fans). **Low withdrawal, high consumption** (evaporation) |
| **RN** | Recirculating, Natural-draft tower (the big hyperbolic towers) |
| **RF** | Recirculating, Forced-draft tower |
| **RC** | Recirculating with cooling pond. ⚠️ Not refined coal here |
| **DC** | Dry cooling (air-cooled condenser). ~Zero water, efficiency penalty in heat |
| **HRI** | Hybrid dry / induced-draft wet |
| **Cooling System Type** | Open / Closed / Dry-Hybrid / Other (coarse grouping of the above) |
| **Water Type** | Fresh, Saline, Brackish, Reclaimed, Other |

## Other
| Term | Meaning |
|---|---|
| **CHP** | Combined Heat and Power (cogeneration): plant also sells useful heat/steam |
| **Rankine cycle** | The steam cycle: boil water → turbine → **condense** (that's where cooling water goes) → pump back |
| **Brayton cycle** | The gas-turbine cycle: no condenser, so no cooling water |
| **Block** | (our term) a plant's CC part or steam part. One row = block × month |
