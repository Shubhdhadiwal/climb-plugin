# CLIMB factors and defaults

Copied from the "Library - Factors" sheet of the CLIMB offline workbook (December 2026). Each figure keeps the source given there.

## Global warming potentials (100 years)

| Gas | Value | Unit | Source |
|---|---|---|---|
| CO2 | 1 | times CO2 | IPCC AR5, 100 years |
| Methane (CH4) | 28 | times CO2 | IPCC AR5, 100 years |
| Nitrous oxide (N2O) | 265 | times CO2 | IPCC AR5, 100 years |

## Fuel factors (per litre or kg of fuel saved)

| Fuel | CO2 kg | CH4 kg | N2O kg |
|---|---|---|---|
| Diesel (litre) | 2.68 | 0.0001409 | 0.0001409 |
| Petrol (litre) | 2.27 | 0.001082 | 0.0001049 |
| CNG (kg) | 2.69 | 0.004416 | 0.000144 |
| LPG (kg) | 2.99 | 0.002933 | 9.5e-06 |

Source: IPCC 2006 Guidelines, Vol. 2: CO2 from Table 1.4 with default calorific values and densities; CH4 and N2O for road transport, Table 3.2.2

## CLIMB defaults

| Item | Value | Unit | Note |
|---|---|---|---|
| Discount rate | 0.08 | % a year | CLIMB default |
| Economic discount rate | 0.09 | % a year | CLIMB default |
| Yearly rise in income and savings | 0.02 | % a year | CLIMB default |
| Yearly rise in costs | 0.03 | % a year | CLIMB default |
| Lowest DSCR lenders accept | 1.25 | times | CLIMB default |
| Value of a tonne of CO2e to society | 45 | USD | CLIMB default, converted at the exchange rate |
| Design and supervision | 0.08 | % of cost | CLIMB default |
| Contingency | 0.1 | % of cost | CLIMB default |
| Taxes | 0 | % of cost | CLIMB default |
| On-costs on salaries | 0.2 | % of salary | CLIMB default |
| Upkeep when the action has none | 0.02 | % of capital cost a year | CLIMB default |
| Solar output per kWp | 1400 | kWh a year | CLIMB default; use a solar map such as the Global Solar Atlas |
| Wind capacity factor | 0.25 | % of the year at full output | CLIMB default |
| Project life when the action has none | 20 | years | CLIMB default, between 1 and 30 |

## Jobs factors

| Kind of project | Value | Unit | Source |
|---|---|---|---|
| Rooftop solar | 24.72 | jobs per MW (24.22 to build + 0.5 lasting) | CEEW, NRDC and SCGJ (2019) |
| Ground-mounted solar | 3.45 | jobs per MW (2.95 to build + 0.5 lasting) | CEEW, NRDC and SCGJ (2019) |
| Wind | 1.26 | jobs per MW (0.76 to build + 0.5 lasting) | CEEW, NRDC and SCGJ (2019) |
| Energy efficiency | 7.72 | jobs per USD 1 million | Garrett-Peltier (2017), United States |
| Renewable energy | 7.49 | jobs per USD 1 million | Garrett-Peltier (2017), United States |
| Public transport | 26 | jobs per USD 1 million | Pollin (2009), United States |
| Other infrastructure | 17 | jobs per USD 1 million | Pollin (2009), United States |

Percentages above are shares: 0.08 means 8%.

The jobs factors from United States studies are indications only. The plugin does not work out jobs itself: type a jobs figure (`jobs`) from a local study or from these factors, and say which.

Grid emission factors and exchange rates for every country are in library/grid_and_fx.csv. Some official factors, such as India's CEA factor, cover CO2 only; the source column says which.

## Activity defaults (plugin additions, scripts/helpers.py)

What an action replaces and how much it saves per unit of size, so the GHG cut and savings are worked out without asking. Checked on 18 December 2026; replace with local figures when the city has them.

| Action | Default per unit | Source |
|---|---|---|
| Electric bus (replaces a diesel bus) | 148 km a day × 300 days = 44,400 km a year; diesel bus 3.74 km per litre, so about 11,872 litres of diesel saved; electric bus 0.85 kWh per km, so about 37,740 kWh used | ICCT and MANIT, Electrifying urban public fleets, Indore (Oct 2026): 148 km a day median, 0.85 kWh per km. C40, Benefits of Urban Climate Action (July 2020), BMTC 2018-19: 3.74 km per litre. 300 days: Assumption |
| Hydrogen fuel cell bus (replaces a diesel bus) | Same diesel saved; 9 kg of hydrogen per 100 km (about 3,996 kg a year); hydrogen about Rs 400 per kg; bus about Rs 2.5 crore | JIVE 2 fuel cell buses: 5.5 to 9.1 kg per 100 km (CORDIS, Nov 2025). The Week, Why India is betting big on hydrogen buses (May 2026): about 1 kg per 10 km, about Rs 40 per km, Rs 2.5 crore a bus |
| Making hydrogen | Green: 2 kg CO2e per kg (the limit, to be safe). Grey (natural gas): 11 kg CO2e per kg | India Green Hydrogen Standard, MNRE (Aug 2023): up to 2 kg CO2e per kg. IEA Global Hydrogen Review 2024: 10 to 12 kg CO2e per kg from unabated natural gas |
| LED streetlight (replaces HPSV) | 672 kWh saved a light a year | Street Light National Programme: 8,806 million kWh a year saved by 13.1 million LED streetlights (PIB, 1 Aug 2024) |
| LED lamp in buildings | 130 kWh saved a lamp a year | UJALA: 47,768 million kWh a year saved by 36.78 crore LED bulbs (PIB dashboard, Sept 2021) |
| Energy-efficient pump | kW × 20 hours a day × 365 days × 25% saving | Assumption: confirm hours and saving with a pump energy audit |
| Diesel price, India | Rs 95.20 per litre | Delhi pump price on 16 December 2026 (HDFC Sky fuel price report) |

Emissions from making hydrogen go in as a negative "other GHG cut", so the GHG cut shown is diesel avoided minus hydrogen production. Anything the user confirms that is not here can be saved to My Library (scripts/mylib.py) with its source.
