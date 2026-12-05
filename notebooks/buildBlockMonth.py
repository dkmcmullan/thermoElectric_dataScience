"""Multi-year version of dataMergingAndPreProcessing.ipynb.

The body of buildBlockMonth() is the notebook's code, copied cell by cell with
the same comments. The only changes are:
  * file paths are built from the year instead of hard-coded to 2024
  * a 'year' column is added to the final table
  * the cells are indented inside a function, and it returns blockMonth

Usage from a notebook in this folder:
    from buildBlockMonth import buildBlockMonth, buildAllYears
    blockMonth2019 = buildBlockMonth(2019)
    blockMonthAll = buildAllYears()

Or from a terminal (writes data/processed/blockMonth_allYears.csv):
    python buildBlockMonth.py
"""
import time
from pathlib import Path

import pandas as pd
import numpy as np

# data/raw/<year>/ holds cooling_detail_<year>.xlsx, eia923_sched2_5_<year>.xlsx and eia923_sched8_<year>.xlsx
RAW_DIR = Path(__file__).resolve().parent.parent / 'data' / 'raw'
PROCESSED_DIR = Path(__file__).resolve().parent.parent / 'data' / 'processed'


# ---- notebook helper cell (unchanged) ----
def tableCleanup(df):
    df.columns = df.columns.str.replace(r'\s+', ' ', regex=True)   # collapse line breaks and repeated spaces to one space
    df.columns = df.columns.str.strip()
    df = df.replace(['', ' ', '.'], np.nan)
    for col in df.columns:
        try:
            df[col] = pd.to_numeric(df[col])
        except (ValueError, TypeError):     # so we don't try to convert non-numeric columns
            pass
    return df

def sumOrNaN(s):
    return s.sum(skipna=False)

def oneOrMixed(s):
    vals = s.dropna().unique()
    if len(vals) == 0:
        return np.nan
    return vals[0] if len(vals) == 1 else 'mixed'


def buildBlockMonth(year, rawDir=RAW_DIR):
    """Run the whole preprocessing notebook for one year and return blockMonth."""
    yearDir = Path(rawDir) / str(year)

    # ---- notebook cell: loading ----
    # this is the summarized cooling and power generation data for the year
    detailRaw = pd.read_excel(yearDir / f'cooling_detail_{year}.xlsx', sheet_name='Detail', header=2)
    detailRaw = tableCleanup(detailRaw)
    detailRaw = detailRaw.drop(columns=['', '.1'])
    assert detailRaw.columns.is_unique, "Duplicate column names found in detailRaw. Please check the data source."
    # label each Detail row's cycle from its prime mover
    pm = detailRaw['Generator Prime Mover Code']
    detailClean = detailRaw.copy()
    detailClean['cycle'] = np.select([pm.isin(['CT', 'CA', 'CS', 'CC']), pm == 'ST'],
                                     ['CC', 'steam'], default='other')

    # plants where one cooling system serves more than one cycle type
    coolingCycles = detailClean.groupby(['Plant Code', 'Cooling ID'])['cycle'].nunique()
    sharedPlants = coolingCycles[coolingCycles > 1].index.get_level_values('Plant Code').unique()
    detailClean.loc[detailClean['Plant Code'].isin(sharedPlants), 'cycle'] = 'shared'

    # this is the detailed view of fuel consumption and power generation for the year
    # this is where we'll get our thermal efficiency data from
    genFuelRaw = pd.read_excel(yearDir / f'eia923_sched2_5_{year}.xlsx', sheet_name='Page 1 Generation and Fuel Data', header=5)
    genFuelRaw = tableCleanup(genFuelRaw)
    assert genFuelRaw.columns.is_unique, "Duplicate column names found in genFuelRaw. Please check the data source."

    # this is the detailed cooling data for the year.
    # I'm not sure if we'll actually use this, but it does have detailed cooling temperature data
    coolTempRaw = pd.read_excel(yearDir / f'eia923_sched8_{year}.xlsx', sheet_name='8D Cooling System Information', header=4)
    coolTempRaw = tableCleanup(coolTempRaw)
    assert coolTempRaw.columns.is_unique, "Duplicate column names found in coolTempRaw. Please check the data source."

    # ---- notebook cell: genFuel clean / long / monthly ----
    # drop small generator estimates (99999) and plant 8825 (no operator/state, no data)
    genFuelClean = genFuelRaw[(genFuelRaw['Plant Id'] != 99999) &
                                        (genFuelRaw['Operator Id'].notna())].copy()
    genFuelClean['Nuclear Unit Id'] = genFuelClean['Nuclear Unit Id'].fillna(0)

    # this section tells me what columns are month-by-month, which I convert into long format for easier analysis.
    monthBools = genFuelClean.columns.str.startswith(('Elec_MMBtu', 'Netgen'))
    monthCols = genFuelClean.columns[monthBools]

    # this is the actual conversion into long format.
    genFuelLong = pd.melt(genFuelClean,
            id_vars=['Plant Id', 'Operator Id', 'Plant State', 'Combined Heat And Power Plant',
                     'Nuclear Unit Id', 'Reported Prime Mover', 'Reported Fuel Type Code'],
            value_vars=monthCols)

    # row checks to make sure everything is as expected.  Easier than counting.
    assert len(monthCols) == 24
    assert len(genFuelLong) == len(genFuelClean) * 24

    # now we gotta split the "variable" column into two separate columns, one for the variable name and one for the month.
    genFuelLong[['Variable', 'Month']] = genFuelLong['variable'].str.split(' ', expand=True)
    genFuelLong = genFuelLong.drop(columns=['variable'])
    genFuelLong.rename(columns={'Variable': 'Measure'}, inplace=True)
    genFuelLong['Month'] = pd.to_datetime(genFuelLong['Month'], format='%B').dt.month # swap the month name for a month number for easier analysis.

    genFuelMonthly = genFuelLong.pivot(index=['Plant Id', 'Operator Id', 'Plant State', 'Combined Heat And Power Plant',
                     'Nuclear Unit Id', 'Reported Prime Mover', 'Reported Fuel Type Code', 'Month'], columns='Measure', values='value').reset_index()
    assert len(genFuelMonthly) == len(genFuelClean) * 12

    # ---- notebook cell: thermal / steam filtering and block-month sums ----
    # Filtering for fuel-burning power plants only.
    thermalBools = genFuelMonthly['Reported Prime Mover'].isin(('ST', 'CT', 'CA', 'CS', 'GT', 'IC'))
    noFuelBools = genFuelMonthly['Reported Fuel Type Code'].isin(('GEO', 'SUN', 'WH', 'PUR'))
    genFuelThermal = genFuelMonthly[thermalBools & ~noFuelBools].copy()

    # further filtering for steam plants only, since we need water consumption data for thermal efficiency calculations.
    # not throwing these away though, since these are commonly used in water-stressed regions.
    noWaterBools = genFuelThermal['Reported Prime Mover'].isin(('GT', 'IC'))
    genFuelSteam = genFuelThermal[~noWaterBools].copy()

    fuelGroups = {'NG': 'gas', 'NUC': 'nuclear',
                  'BIT': 'coal', 'SUB': 'coal', 'LIG': 'coal', 'RC': 'coal',
                  'WC': 'coal', 'ANT': 'coal', 'SGC': 'coal'}
    genFuelSteam['cycle'] = np.where(genFuelSteam['Reported Prime Mover'].isin(('CT', 'CA', 'CS')), 'CC', 'steam')
    genFuelSteam.loc[genFuelSteam['Plant Id'].isin(sharedPlants), 'cycle'] = 'shared'
    genFuelSteam['fuelGroup'] = genFuelSteam['Reported Fuel Type Code'].map(fuelGroups).fillna('other')

    genFuelBlockMonth = (genFuelSteam
                         .groupby(['Plant Id', 'cycle', 'Month'])[['Netgen', 'Elec_MMBtu']]
                         .sum(min_count=1)
                         .reset_index())
    assert not genFuelBlockMonth.duplicated(['Plant Id', 'cycle', 'Month']).any()

    # ---- notebook cell: primary fuel and CHP flag ----
    # primary fuel of each block over the whole year (most MMBtu)
    fuelTotals = genFuelSteam.groupby(['Plant Id', 'cycle', 'fuelGroup'])['Elec_MMBtu'].sum().reset_index()
    primaryFuel = (fuelTotals.sort_values('Elec_MMBtu', ascending=False)
                             .drop_duplicates(['Plant Id', 'cycle'])
                             .rename(columns={'fuelGroup': 'primaryFuel'})
                             [['Plant Id', 'cycle', 'primaryFuel']])
    genFuelBlockMonth = genFuelBlockMonth.merge(primaryFuel, on=['Plant Id', 'cycle'],
                                                how='left', validate='many_to_one')

    # CHP = the block reported as combined heat and power; its heat rate relies on EIA's fuel split
    genFuelSteam['isCHP'] = genFuelSteam['Combined Heat And Power Plant'] == 'Y'
    chpFlag = (genFuelSteam.groupby(['Plant Id', 'cycle', 'Month'])['isCHP']
                           .any()
                           .reset_index())

    # finalized, cleaned power generation and fuel consumption data.
    genFuelBlockMonth = genFuelBlockMonth.merge(chpFlag, on=['Plant Id', 'cycle', 'Month'],
                                                how='left', validate='one_to_one')

    # ---- notebook cell: water ----
    W = 'Water Withdrawal Volume (Million Gallons)'
    C = 'Water Consumption Volume (Million Gallons)'
    # one row per cooling system per month (water is repeated on every generator row)
    # this assert is a stupid check that the duplicates we want to drop are actually duplicates.
    # Unnecessary for this dataframe, but it makes me feel better.
    assert (detailClean.groupby(['Plant Code', 'Cooling ID', 'Month'])[[W, C]].nunique() <= 1).all().all()
    detailCooling = detailClean.drop_duplicates(['Plant Code', 'Cooling ID', 'Month']).copy()

    # This is a bit of a quirk of this spreadsheet.  The 923 is the monthly cooling data, but it's not always filled in.
    # The 860 is the yearly, and it's virtually complete, so it's used as a fallback.
    detailCooling['coolType'] = detailCooling['923 Cooling Type'].fillna(
        detailCooling['860 Cooling Type 1'].str.extract(r'\((\w+)\)')[0])

    # missing-water rules
    noWater = detailCooling[W].isna() & detailCooling[C].isna()
    isDry = detailCooling['coolType'] == 'DC'
    detailCooling.loc[isDry & noWater, [W, C]] = 0                       # dry cooling uses ~no water
    isOnce = detailCooling['coolType'].isin(['ON', 'OC'])
    detailCooling.loc[isOnce & detailCooling[W].notna() & detailCooling[C].isna(), C] = 0   # once-through: ~no consumption

    noWater = detailCooling[W].isna() & detailCooling[C].isna()          # recompute after the fills
    notRunning = (detailCooling['Cooling Unit Hours in Service'] == 0) | (detailCooling['Cooling Status'] != 'OP')
    detailCooling = detailCooling[~(noWater & notRunning)]               # off, and nothing reported

    # physically impossible: consumed more than withdrawn, or negative consumption
    impossible = (detailCooling[C] > detailCooling[W]) | (detailCooling[C] < 0)
    detailCooling.loc[impossible, [W, C]] = np.nan

    #finalized, cleaned thermoelectric cooling data.
    detailBlockMonth = (detailCooling
                        .groupby(['Plant Code', 'cycle', 'Month'])
                        .agg(withdrawal=(W, sumOrNaN),
                             consumption=(C, sumOrNaN),
                             coolType=('coolType', oneOrMixed),
                             waterType=('Water Type', oneOrMixed),
                             state=('State', 'first'))
                        .reset_index())
    assert not detailBlockMonth.duplicated(['Plant Code', 'cycle', 'Month']).any()

    # ---- notebook cell: intake temperatures ----
    TA = 'Intake Average Temperature (ºF)'
    TM = 'Intake Maximum Temperature (ºF)'

    # each cooling system's cycle block, from the detail table (IDs as text so both tables match)
    coolingCycle = (detailClean[['Plant Code', 'Cooling ID', 'cycle']]
                    .drop_duplicates(['Plant Code', 'Cooling ID']))

    coolTempClean = coolTempRaw.copy()
    coolTempClean['Cooling System ID'] = coolTempClean['Cooling System ID'].astype(str)
    coolTempClean.loc[coolTempClean[TA] == 0, [TA, TM]] = np.nan
    coolTempClean = coolTempClean.merge(coolingCycle,
                                        left_on=['Plant ID', 'Cooling System ID'],
                                        right_on=['Plant Code', 'Cooling ID'],
                                        how='inner', validate='many_to_one')

    # average intake temperatures per block-month.
    # This show all the cooling systems as averages, but going generator-by-generator would make this dataframe huge.
    coolTempBlockMonth = (coolTempClean
                          .groupby(['Plant Code', 'cycle', 'Month'])
                          .agg(intakeTempAvg=(TA, 'mean'),
                               intakeTempMax=(TM, 'max'))
                          .reset_index())
    assert not coolTempBlockMonth.duplicated(['Plant Code', 'cycle', 'Month']).any()

    # attach to the water table
    rowsBefore = len(detailBlockMonth)
    detailBlockMonth = detailBlockMonth.merge(coolTempBlockMonth, on=['Plant Code', 'cycle', 'Month'],
                                              how='left', validate='one_to_one')
    assert len(detailBlockMonth) == rowsBefore

    # ---- notebook cell: final merge ----
    # This is the MAIN dataframe that will be used for analysis.
    blockMonth = genFuelBlockMonth.merge(detailBlockMonth,
                                         left_on=['Plant Id', 'cycle', 'Month'],
                                         right_on=['Plant Code', 'cycle', 'Month'],
                                         how='inner', validate='one_to_one')
    blockMonth = blockMonth.drop(columns=['Plant Code'])   # duplicate of Plant Id after the merge

    # ---- notebook cell: metrics ----
    blockMonth = blockMonth[blockMonth['Netgen'] >= 0].copy()   # negative = idle units drawing station power
    blockMonth['thermalEfficiency'] = ((blockMonth['Netgen'] * 3.412) / blockMonth['Elec_MMBtu']).where(
        blockMonth['Elec_MMBtu'] > 0
    )     # netgen is in MWh, so multiply by 3.412 to get MMBtu.  Divide by Elec_MMBtu to get a unitless ratio.

    blockMonth['withdrawalIntensity'] = ((blockMonth['withdrawal'] * 1e3) / blockMonth['Netgen']).where(
        blockMonth['Netgen'] > 0
    )   # gallons per KWh

    blockMonth['consumptionIntensity'] = (blockMonth['consumption'] * 1e3) / blockMonth['Netgen'].where(
        blockMonth['Netgen'] > 0
    )   # gallons per KWh

    # ---- new for the multi-year version ----
    blockMonth.insert(0, 'year', year)   # record which year each row came from
    return blockMonth


def availableYears(rawDir=RAW_DIR):
    """Every data/raw/<year>/ folder name that is a 4-digit year, sorted."""
    return sorted(int(p.name) for p in Path(rawDir).iterdir() if p.is_dir() and p.name.isdigit() and len(p.name) == 4)


def buildAllYears(years=None, rawDir=RAW_DIR):
    """Run buildBlockMonth for every year folder and stack the results into one table."""
    if years is None:
        years = availableYears(rawDir)
    tables = []
    for year in years:
        start = time.time()
        tables.append(buildBlockMonth(year, rawDir))
        print(f'{year}: {len(tables[-1]):,} block-months ({time.time() - start:.0f} s)')
    blockMonthAll = pd.concat(tables, ignore_index=True)
    # each plant block appears once per month per year
    assert not blockMonthAll.duplicated(['year', 'Plant Id', 'cycle', 'Month']).any()
    return blockMonthAll


if __name__ == '__main__':
    blockMonthAll = buildAllYears()
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    outPath = PROCESSED_DIR / 'blockMonth_allYears.csv'
    blockMonthAll.to_csv(outPath, index=False)
    print(f'Saved {len(blockMonthAll):,} rows x {blockMonthAll.shape[1]} columns to {outPath}')
