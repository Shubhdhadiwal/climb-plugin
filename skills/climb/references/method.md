# How CLIMB works out the numbers

The same formulas as the Calculations, Cash flow, Results, Funding options and Screening sheets of the CLIMB offline workbook (December 2026), which match the online tool's checks. scripts/climb_model.py does all of this; use this page to explain a figure. Keys in `code` are the inputs in inputs.md. Percentages are shares (8% = 0.08).

## 1. Yearly figures at base-year prices (Calculations sheet)

- Main item = size x cost per unit; plus sub-components total
- **Capital cost** = (main item + sub-components) x (1 + design + contingency + taxes) + other capital cost
- Electricity = solar capacity x output per kWp, or the typed kWh if one is given
- Savings = electricity x electricity price + fuel saved x fuel price + other savings
- Income = units sold x price per unit + other income
- Upkeep = capital cost x upkeep %
- Staff = staff x monthly salary x 12 x (1 + on-costs)
- New electricity cost = new electricity used x electricity price
- **Running costs** = upkeep + staff + new electricity cost + other running cost
- **Greenhouse gas cut (tCO2e a year)** = (electricity - new electricity used x (1 - renewable share)) x grid factor / 1000 + fuel saved x (CO2 factor + CH4 factor x 28 + N2O factor x 265) / 1000 + other cut
- Avoided losses = value exposed x share damaged x chance a year x share avoided; **wider benefits** = avoided losses + other wider benefits

## 2. Moving prices to the start year

- Years moved = start year - price base year (between 0 and 30)
- Capital cost, replacement and running costs x (1 + yearly rise in costs)^years
- Income and savings x (1 + yearly rise in income)^years
- Year-1 surplus = income and savings - running costs (start-year prices)
- Value of a tonne of CO2e = ROUND(45 USD x exchange rate, 0)

## 3. Cash flow, years 0 to 30 (Cash flow sheet)

- The project runs in years 1 to life (life up to 30).
- Year 0: capital cost. Replacement cost in its replacement year.
- Income and savings in year y = year-1 value x (1 + rise in income)^(y - 1); running costs likewise with the rise in costs.
- Net cash flow = income and savings - running costs - capital and replacement
- Value to society each year = GHG cut x value of a tonne + wider benefits
- Discount factor = 1 / (1 + discount rate)^y; economic factor uses the economic discount rate.

## 4. Results (Results sheet)

- **NPV** = sum of discounted net cash flows
- **IRR** = rate at which the NPV is 0 (Excel IRR)
- **Payback** = capital cost / year-1 surplus ("Never" if the surplus is 0 or less)
- **Discounted payback** = number of years in which the cumulative discounted cash flow is still below 0 ("Not within life" if it never turns positive)
- **Cost recovery** = income and savings / running costs; **yearly support needed** = running costs - income and savings, if above 0
- **Break-even income** = discounted (capital + running costs) / discounted growth of income: the year-1 income and savings that would make the NPV 0
- **Grant needed to break even (viability gap)** = -NPV if NPV is below 0; also as a share of capital cost
- **Levelised cost** = discounted (capital + running costs) / (yearly output x discounted operating years), if a yearly output is given
- **Cost per tonne of CO2e** = -NPV / discounted lifetime GHG cut (a negative figure means it saves money per tonne)
- **Economic NPV** = discounted (income and savings + value to society) - discounted (capital + running costs), at the economic discount rate; **economic IRR** on (net cash flow + value to society); **benefit-cost ratio** = discounted benefits / discounted costs
- **Reading:** Pays for itself (NPV above 0); Good for society, needs a grant (NPV 0 or below, economic NPV above 0); Needs a rethink (both 0 or below).
- **What if a figure is 20% off:** change in NPV = -20% x discounted capital; +/-20% x year-1 income x discounted growth; -20% x discounted running costs; and carbon credits at 100 a tonne x discounted GHG cut.

## 5. Funding options

See funding.md.

## 6. Screening (Screening sheet)

- Eight criteria, each 1 (low) to 3 (high), total out of 24, all weighted equally: climate impact, financial viability, climate risk reduction, scalability, city development priority, political acceptability, technology readiness, funding secured.
- Financial viability is worked out: 3 if NPV above 0, 2 if economic NPV above 0, else 1. The others are the user's judgement; the workbook leaves them blank in the example, so its total is 3 out of 24.
- **Bankability signals** (six): earns income or saves money; covers its running costs; pays for itself or a grant of 30% or less closes the gap; at least one funding option repays its loan; climate benefit is measured (GHG cut or wider benefits above 0); start date and owner set. **Strong** with 5 or 6, **Moderate** with 3 or 4, **Weak** below 3.

## Limits of the method

Preliminary screening only. No tax, depreciation, inflation beyond the growth rates, financing during construction, or risk analysis. It does not replace a detailed project report (DPR), a full financial appraisal or a lender's due diligence.
