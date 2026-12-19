# CLIMB inputs

Every input the calculation script takes, in the order of the six CLIMB project steps. The key is the name to use in project.json. Percentages are written as decimals: 8% is 0.08. Amounts are in the project's own currency.
"Default" is what the script uses if the key is left out. Library files are in references/library/ and can be searched with scripts/lookup.py.

## Step 1: What is the project?

| Key | Item | Unit | Default | Where to find it |
|---|---|---|---|---|
| `name` | Project name |  |  | A short name, such as "Solar PV at the water treatment plant (1.5 MWp)". |
| `city` | City |  |  | The city or town. |
| `country` | Country |  |  | Sets the currency, exchange rate and grid emission factor from the Library (grid_and_fx.csv) if those are not given. |
| `sector` | Sector |  |  | Library actions.csv, column Sector. |
| `action` | Climate action |  |  | Library actions.csv, column Climate action. It gives the type, life, upkeep and unit of size. |
| `owner` | Implementing agency |  |  | The department or body that builds and runs it. Needed for the bankability check. |
| `start` | Start year | year | same as price base year | The year construction begins. |
| `pyear` | Price base year | year | this year | The year the typed prices are from. CLIMB takes typed prices as this calendar year's. |
| `life` | Project life | years | 20 | actions.csv, column Life, for the action; 1 to 30. |

## Step 2: What will it cost to build?

| Key | Item | Unit | Default | Where to find it |
|---|---|---|---|---|
| `size` | Size | unit of the action (kWp, km, number...) | 0 | From a study, a DPR or an asset count. |
| `uc` | Cost per unit | currency per unit | 0 | A recent local tender rate or quote is best. Otherwise unit_costs.csv (indicative benchmark), converted to the local currency with lookup.py convert. |
| `comps` | Sub-components total (optional) | currency | 0 | Total of parts with their own price, such as batteries, chargers or gauge stations. |
| `des` | Design and supervision | share of cost | 0.08 | CLIMB default 8%. Use 0 if the cost per unit already includes it. |
| `cont` | Contingency | share of cost | 0.1 | CLIMB default 10%. |
| `tax` | Taxes | share of cost | 0 | CLIMB default 0%. Local GST or VAT on works if it applies. |
| `coth` | Other capital cost | currency | 0 | Any other one-off cost, such as land. |
| `repl` | Replacement cost (once, during the life) | currency | 0 | For example a battery or inverter replacement. |
| `replyr` | Replacement year | year of life (1, 2, 3...) | 0 | 0 if there is no replacement. |

## Step 3: What will it earn or save each year?

| Key | Item | Unit | Default | Where to find it |
|---|---|---|---|---|
| `pvkwp` | Solar PV capacity that makes electricity | kWp | 0 | For a solar project, the same as the size. 0 for other projects. |
| `pvy` | Yearly output per kWp of solar | kWh per kWp | 1400 | CLIMB default 1,400. Better: a solar map such as the Global Solar Atlas, or capacity use factor x 8,760. |
| `kwhtyped` | Electricity saved or generated, typed (optional) | kWh a year | 0 | Replaces capacity x output. From energy audits or 12 months of bills. |
| `tariff` | Electricity price | currency per kWh | 0 | The tariff the city pays (from its bills), or the sale price for energy sold. grid_and_fx.csv has prices for some countries. |
| `fuelL` | Fuel saved | litres (or kg) a year | 0 | For vehicle or generator projects: from fuel logs. |
| `fuelP` | Fuel price | currency per litre (or kg) | 0 | Local pump price. |
| `soth` | Other savings | currency a year | 0 | Any other yearly saving to the city. |
| `rq` | Units sold a year | units a year | 0 | For example tickets, tonnes of compost or kWh sold. |
| `rp` | Price per unit sold | currency per unit | 0 | Fare, fee or tariff. |
| `roth` | Other income | currency a year | 0 | Rents, advertising, and so on. |

## Step 4: What will it cost to run?

| Key | Item | Unit | Default | Where to find it |
|---|---|---|---|---|
| `mnt` | Upkeep (maintenance) | share of capital cost a year | 0.02 | actions.csv, column Upkeep, for the action. CLIMB default 2%. |
| `staff` | Staff | people | 0 | Extra staff needed to run it. |
| `sal` | Monthly salary per person | currency a month | 0 | Local pay scales. |
| `oncost` | On-costs on salaries | share of salary | 0.2 | CLIMB default 20% (benefits, insurance). |
| `kwhu` | New electricity used | kWh a year | 0 | For example to charge electric vehicles. |
| `ooth` | Other running cost | currency a year | 0 | Insurance, consumables, and so on. |

## Step 5: Climate and wider benefits

| Key | Item | Unit | Default | Where to find it |
|---|---|---|---|---|
| `ef` | Grid emission factor | tCO2e per MWh (= kg per kWh) | 0.473 (or from the country) | grid_and_fx.csv, column Factor CLIMB uses, for the country, or a state or utility factor if published. World average 0.473 if unknown. |
| `reu` | Renewable share of the new electricity used | share | 0 | Only for New electricity used in step 4. |
| `efd` | CO2 per litre (or kg) of fuel saved | kg CO2 | 2.68 | factors.md, by fuel (diesel 2.68). |
| `ch4f` | Methane per litre (or kg) of fuel saved | kg CH4 | 0.0001409 | factors.md, by fuel. |
| `n2of` | Nitrous oxide per litre (or kg) of fuel saved | kg N2O | 0.0001409 | factors.md, by fuel. |
| `gwpch4` | Global warming potential of methane | times CO2 | 28 | IPCC AR5, 100 years (28). |
| `gwpn2o` | Global warming potential of nitrous oxide | times CO2 | 265 | IPCC AR5, 100 years (265). |
| `goth` | Other greenhouse gas cut | tCO2e a year | 0 | A cut worked out elsewhere, for example from a landfill study. |
| `expv` | Value of assets exposed to the hazard | currency | 0 | Adaptation projects: from flood or heat damage records or a risk study. |
| `dmg` | Share damaged in one event | share | 0 |  |
| `prob` | Chance of the event in a year | share | 0 | 1 in 10 years = 0.1. |
| `red` | Share of the damage the project avoids | share | 0 |  |
| `woth` | Other wider benefits | currency a year | 0 | For example health or time savings in money. |
| `out` | Yearly output, for the levelised cost (optional) | units a year | 0 | For example passenger trips or cubic metres of water. |
| `jobs` | Jobs to build it | job-years |  | A local study, or the jobs factors in factors.md (say which). |

## Assumptions (CLIMB defaults, change only with a reason)

| Key | Item | Unit | Default | Where to find it |
|---|---|---|---|---|
| `dr` | Discount rate | share a year | 0.08 | CLIMB default 8%. Or the rate the finance department or lender uses. |
| `edr` | Economic (social) discount rate | share a year | 0.09 | CLIMB default 9%. |
| `gR` | Yearly rise in income and savings | share a year | 0.02 | CLIMB default 2%. |
| `gC` | Yearly rise in costs | share a year | 0.03 | CLIMB default 3%. |
| `mindscr` | Lowest DSCR lenders usually accept | times | 1.25 | CLIMB default 1.25 (lenders usually ask 1.20 to 1.30). |
| `fx` | Exchange rate | currency per USD | 1.0 (or from the country) | grid_and_fx.csv, column Currency per USD. Filled from the country if not given. |
| `cvalusd` | Value of one tonne of CO2e to society | USD per tCO2e | 45 | CLIMB default 45 USD, converted at the exchange rate and rounded. |
| `cityrev` | City yearly revenue (optional) | currency a year |  | From the budget book. Shows repayments as a share of revenue. |

## Step 6 and screening

| Key | What it is | Default |
|---|---|---|
| `currency` | Currency code, such as INR, MYR or KES | from the country, if given |
| `adaptation` | Is this an adaptation project? (true or false) | false |
| `private_partner` | Could a private company build or run it, paid from its income or a fee? Yes, Maybe, No or Not sure | Not sure |
| `options` | Up to three funding options, each `{"name", "g" (grant share), "l" (loan share), "instr" (instrument), "r" (interest rate), "t" (loan years)}`. Own funds are the rest. | Own funds only; Green loan 80% at 3.5% for 10 years; 30% grant + 50% loan at 2.5% for 20 years |
| `scores` | Screening scores 1 to 3 for: Climate impact, Climate risk reduction, Scalability, City Development Priority, Political acceptability, Technology readiness, Funding secured. Financial viability is worked out. | not scored |
| `fuel` | Fuel saved: diesel, petrol, cng or lpg. Fills `efd`, `ch4f` and `n2of` from factors.md, so the user is never asked for them | none |
| `build_months` | Months to build. Goes into the concept note's "Duration of implementation" row. Separate from `life`, which is how long the asset keeps working after it is built | 12 (suggest.py) |

## Concept note fields (optional, key `cn`)

Typed words for the concept note; any left out show as "To complete". Keys: `summary`, `obj` (objective), `why` (background and rationale), `benef` (beneficiaries), `cat` (greenfield, brownfield, extension or other), `ptype`, `ent1`, `ent2`, `ent3` (implementing entities and roles), `dur` (duration of implementation; overrides `build_months`), `im` (implementation model), `imsum`, `spec` (location, scope, scale and technology), `adapt` (adaptation benefits in words), `cob` (co-benefits), `bud` (budget allocation), `fsrc` (sources of funding), `sdg`, `ndc`, `ndcx` (NDC alignment and how), `np` (national plans), `lp` (state and local plans), `risk` (how risks are managed), `ask` (support requested), `loc` (location).

## Your city (optional, key `city` in a workspace file)

A workspace file can be one project, or `{"city": {...}, "projects": [...]}`. City keys are the fields of the Your city form, listed with labels, units and notes in `city_form.json` (show them with `city_profile.py`). Shares (`poor`, `rain_chg`) are fractions, for example 0.18 for 18%. Money is in the local currency. Use `climb_workspace.py data.json --city city.json` to add a saved form. Never make up city data; leave out what the user does not have.

## Hydrogen and My Library

- `h2kg`: hydrogen used a year (kg). Shown for information; its cost goes in `ooth` and its production emissions in `goth` (negative). suggest.py fills all three for hydrogen buses (`--h2 green` or `--h2 grey`).
- My Library (`scripts/mylib.py`, file `my_library.json`): entries `{"applies_to": action, part of an action name (such as "hydrogen bus"), priced item or country, "key", "value", "currency", "unit", "source", "date"}` and new actions (same columns as actions.csv, plus Source). Keys are any input above; keys ending in `_per_unit` are multiplied by the size; `h2ef` (kg CO2e per kg of hydrogen) and `h2price` (price per kg) recompute the hydrogen lines. Country entries apply first, then the priced item, then part of an action name, then the full action name, so the most specific wins. An entry may also carry `"city"`: it then applies only in that city and wins over the same entry without a city. `mylib.py save-project project.json` saves every value whose source starts with `you` or `Research` (see its keys in mylib.py: action, country, country and city, per unit, or action and city for `expv`, `prob` and `red`), and adds a new action; `save-city` and `city` keep and bring back a Your city profile.

## Adaptation projects

For an action whose Library type is Adaptation, CLIMB values the project by the losses it avoids, not by emissions. `suggest.py` takes `--hazard`, `--loss-event` (damage in one bad event, local currency), `--every` (a bad event about once every N years) and `--cut` (share of the damage avoided, 50 or 0.5; add `--cut-assumed` when it is a choice, not a study). It writes `expv` = damage in one event, `dmg` = 1, `prob` = 1 / N and `red` = share avoided; avoided losses a year = expv × dmg × prob × red. Emission rows are hidden for these actions, and the concept note says the GHG row does not apply.
