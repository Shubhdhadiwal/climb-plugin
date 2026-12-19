# CLIMB funding options

How CLIMB tests ways to pay for a project (step 6 of a project, and the Funding options sheet of the offline workbook). Sources: the CLIMB offline workbook (December 2026) and the Guidebook in a copy of the online tool saved on 14 December 2026.

## Four kinds of money

Each option splits the capital cost in the start year, so a grant is never treated as a loan:

- **Grants and other money not repaid:** government transfers and scheme grants, viability gap funding, climate fund grants, city climate fund grants, CSR and philanthropy. They lower the amount to finance.
- **Loans, bonds and leases:** repaid with interest. Only these are tested with the interest rate, tenor and DSCR.
- **The city's own money:** whatever is left, from the budget, taxes, charges or land value capture.
- **Private partner, delivery or risk-sharing (optional):** PPP, energy performance contracts and ESCOs, power purchase agreements, equity, guarantees and insurance. These change who builds, runs or carries the risk; they are not grants or loans. The plugin does not model them; it notes them as a route.

Crowdfunding: donation-based is a grant, lending-based is a loan, equity crowdfunding is ownership (private partner), not debt. A city climate fund usually gives grants, but some lend.

## The three default options

| Option | Grant share | Loan share | Loan, bond or lease | Interest rate | Tenor | Source |
|---|---|---|---|---|---|---|
| Own funds only | 0% | 0% | None (own funds) | 0% | 10 years | Worked example in online CLIMB |
| Green loan | 0% | 80% | Green loan with interest subsidy | 3.5% | 10 years | Library - Finance, typical rate and tenor |
| 30% grant + loan | 30% | 50% | Concessional finance or low-cost project debt | 2.5% | 20 years | Library - Finance, typical rate and tenor |

Own funds are the rest: 1 - grant share - loan share. Typical rates and tenors for other instruments are in library/finance.csv (mostly from the CCFLA Financial Instruments Toolkit). Search it with `python3 scripts/lookup.py finance <words>`. These are illustrative structures for screening, not offers from a funder.

## Example structures (illustrations, not recommendations)

| Kind of project | Grant | Loan | Own funds |
|---|---|---|---|
| Earns or saves money, such as solar on buildings | 0 to 20% | 60 to 80% | about 20% |
| Partly earns money, such as electric buses | 30 to 50% | 30 to 50% | the rest |
| Public benefit only, such as flood walls | 70 to 100% | 0% | the rest |

Real shares depend on the funder's rules and the city's borrowing limits. Typical mixes: grant + own funds suits projects with little revenue, such as drainage; grant + concessional loan suits projects with some surplus but a viability gap; a loan, bond, lease or PPP suits projects that pay for themselves.

## What is worked out for each option

- Grant, loan and own funds = capital cost in the start year x each share.
- Loan schedule: equal repayments of principal over the tenor, interest on what is still owed; the balance is rounded to whole currency units each year, as online CLIMB does.
- DSCR each year = (income and savings - running costs) / (interest + principal). **Lowest DSCR** is the smallest year.
- **Loan test:** passes if the lowest DSCR is at least the lowest DSCR lenders accept (1.25 by default; lenders usually ask for 1.20 to 1.30).
- **Largest loan it can carry** = year-1 surplus / 1.25 x (1 - (1 + rate)^-tenor) / rate (surplus / 1.25 x tenor at a 0% rate).
- **Highest yearly repayment as a share of city revenue** (only if city yearly revenue is given).
- **Gap left after the grant** = grant needed to break even - this grant.
- **Return on own funds** = IRR of: - own funds in year 0, then each year income - running costs - replacement - repayment.
- **Most suitable option:** of the options that work (loan test passes, or no loan), the one with the smallest grant, then the smallest own funds. If none works: "None of the options passes the loan test".

## How the plugin chooses the three options (suggest.py)

Options are chosen from the capital cost in USD and whether the project earns or saves money. Rates and tenors come from library/finance.csv.

| Project | Option A | Option B | Option C |
|---|---|---|---|
| Earns or saves nothing | Grant 50% + city budget | Grant 30% + concessional loan 50% (2.5%, 20 years) | City's own budget |
| Earns or saves, under 250,000 USD | City's own budget | Scheme grant or subsidy 30% + city budget | Green loan 80%, bundled with similar projects (3.5%, 10 years) |
| Earns or saves, 250,000 to 5 million USD | City's own budget | Green loan 80% (3.5%, 10 years) | Grant 30% + concessional loan 50% (2.5%, 20 years) |
| Earns or saves, 5 million USD or more | Green loan 80% | Grant 30% + concessional loan 50% | Municipal green bond 80% (5%, 15 years) |

The user can change any option. The 250,000 and 5 million USD lines are rules of thumb for screening, not lender rules.

## How the options are compared (climb_model.py)

For each option the script shows: money the city pays at the start, grant, loan, total interest over the loan, NPV of the city's own cash at the discount rate (own funds in year 0, then the yearly surplus after repayments), return on the city's own money, years and amount of any top-up the city must pay, and the loan test. It then names the best value for the city over the life (highest NPV of own cash, "only if that grant is actually available" when it relies on a grant), the least money at the start, and the interest each loan adds.

**Recommendation.** Under 250,000 USD, a loan of its own is rarely worth it: the script recommends the city budget, or the grant option if a scheme grant is confirmed, and says how much interest a loan would add. In the CLIMB workspace and the concept note made by this plugin, the most suitable option follows the same small-project rule (options that need no loan come first). Above that size the CLIMB rule stands: of the options that work, the smallest grant, then the smallest own funds. The script still prints the CLIMB rule's pick, marked "CLIMB rule pick", so it can be checked against the workbook.

## Funding fit: five questions

1. Does it earn money directly, such as fares, fees or tariffs? (Yes if there is income from sales)
2. Does it cut the city's own bills, such as power or fuel? (Yes if there are savings)
3. After running costs, is money left each year to repay a loan? (Yes if the year-1 surplus is above 0)
4. Are the benefits mainly public, such as safety, health or avoided losses? (Yes if it is an adaptation project, or has no income or savings, or its wider benefits are at least its income and savings)
5. Could a private company build or run it, paid from its income or a fee? (the user's answer: Yes, Maybe, No or Not sure)

Routes that usually suit, in this order:
- City's own budget or a scheme grant or subsidy, if the capital cost is under 250,000 USD (plugin addition).
- Loan or green loan, if there is a surplus and income: repaid from the yearly surplus.
- Grant plus a low-interest loan, if the NPV is 0 or below but there is a surplus.
- Grant plus the city's own funds, if benefits are mainly public and there is no surplus.
- Public-private partnership (PPP) or energy services company, if question 5 is Yes or Maybe.
- Bundle it with similar small projects, if the capital cost is under 5 million USD.
- Municipal or green bond, if over 50 million USD with a surplus (and the city has a credit rating).
- Otherwise: grant plus the city's own funds.

The script prints these from the figures (`funding_fit` and `routes` in its JSON).
