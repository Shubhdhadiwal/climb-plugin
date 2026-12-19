#!/usr/bin/env python3
"""CLIMB screening model: the same formulas as the CLIMB offline Excel workbook
(Inputs, Calculations, Cash flow, Results, Funding options and Screening sheets).

Use:
  python3 climb_model.py project.json            # readable summary
  python3 climb_model.py project.json --json     # every result as JSON
  python3 climb_model.py project.json --cashflow cashflow.csv   # also save the 30-year table
  python3 climb_model.py project.json --html results.html  # interactive results page
  python3 climb_model.py --example               # run the sample worked example
  python3 climb_model.py --check                 # compare with the workbook's 43 check values

project.json holds the inputs (keys are listed in references/inputs.md). Any key you leave
out takes the CLIMB default. Amounts are in one currency throughout (INR in the example).
No packages are needed: plain Python 3.
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- defaults (CLIMB defaults, workbook "Inputs" and "Library - Factors")
DEFAULTS = {
    'name': '', 'city': '', 'country': '', 'sector': '', 'action': '', 'owner': '',
    'start': None, 'pyear': None, 'life': 20,
    'size': 0, 'uc': 0, 'comps': 0, 'des': 0.08, 'cont': 0.10, 'tax': 0, 'coth': 0, 'repl': 0, 'replyr': 0,
    'pvkwp': 0, 'pvy': 1400, 'kwhtyped': 0, 'tariff': 0, 'fuelL': 0, 'fuelP': 0, 'soth': 0, 'rq': 0, 'rp': 0, 'roth': 0,
    'mnt': 0.02, 'staff': 0, 'sal': 0, 'oncost': 0.20, 'kwhu': 0, 'ooth': 0,
    'ef': 0.473, 'reu': 0, 'efd': 2.68, 'ch4f': 0.0001409, 'n2of': 0.0001409, 'gwpch4': 28, 'gwpn2o': 265, 'goth': 0,
    'expv': 0, 'dmg': 0, 'prob': 0, 'red': 0, 'woth': 0, 'out': 0, 'jobs': None,
    'dr': 0.08, 'edr': 0.09, 'gR': 0.02, 'gC': 0.03, 'mindscr': 1.25, 'fx': 1.0, 'cvalusd': 45, 'cityrev': None,
    'currency': '',                # filled from the country (Library) if not given
    'adaptation': False,          # Funding options sheet: "Is this an adaptation project?"
    'private_partner': 'Not sure',  # Funding options sheet: "Could a private company build or run it?" Yes / Maybe / No / Not sure
    'scores': {},                 # Screening sheet hand scores 1-3 (financial viability is worked out)
    'options': [
        {'name': 'Own funds only', 'g': 0, 'l': 0, 'instr': 'None (own funds)', 'r': 0, 't': 10},
        {'name': 'Green loan', 'g': 0, 'l': 0.8, 'instr': 'Green loan with interest subsidy', 'r': 0.035, 't': 10},
        {'name': '30% grant + loan', 'g': 0.3, 'l': 0.5, 'instr': 'Concessional finance or low-cost project debt', 'r': 0.025, 't': 20},
    ],
}
# fuel saved: kg CO2, CH4 and N2O per litre (kg for CNG and LPG). IPCC 2006 Guidelines Vol. 2 (CO2: Table 1.4; CH4 and N2O: road transport, Table 3.2.2)
FUELS = {'diesel': (2.68, 1.409e-4, 1.409e-4), 'petrol': (2.27, 1.082e-3, 1.049e-4), 'cng': (2.69, 4.416e-3, 1.44e-4), 'lpg': (2.99, 2.933e-3, 9.5e-6)}
CRITERIA = ['Climate impact', 'Financial viability', 'Climate risk reduction', 'Scalability', 'City Development Priority',
            'Political acceptability', 'Technology readiness', 'Funding secured']


def num(x, d=0.0):
    if x is None or x == '':
        return d
    return float(x)


def irr(flows, guess=0.1):
    """Rate at which the NPV of flows is 0, like Excel IRR. None if there is no answer."""
    if not any(f > 0 for f in flows) or not any(f < 0 for f in flows):
        return None
    npv = lambda r: sum(f / (1 + r) ** i for i, f in enumerate(flows))
    dnpv = lambda r: sum(-i * f / (1 + r) ** (i + 1) for i, f in enumerate(flows))
    r = guess
    for _ in range(100):  # Newton's method from 10%, as Excel does
        try:
            v, d = npv(r), dnpv(r)
        except (OverflowError, ZeroDivisionError):
            break
        if d == 0:
            break
        nr = r - v / d
        if nr <= -0.999999:
            break
        if abs(nr - r) < 1e-13:
            return nr
        r = nr
    lo, hi = -0.99, 10.0  # fall back to halving the interval
    try:
        flo, fhi = npv(lo), npv(hi)
    except OverflowError:
        return None
    if flo * fhi > 0:
        return None
    for _ in range(300):
        mid = (lo + hi) / 2; fm = npv(mid)
        if flo * fm <= 0:
            hi = mid
        else:
            lo, flo = mid, fm
    return (lo + hi) / 2


def country_values(country):
    """Grid factor, currency and exchange rate for a country from the Library (grid_and_fx.csv)."""
    import csv
    f = os.path.join(HERE, '..', 'references', 'library', 'grid_and_fx.csv')
    try:
        with open(f, newline='', encoding='utf-8') as fh:
            for r in csv.DictReader(fh):
                if r['Country'].strip().lower() == str(country).strip().lower():
                    return r
    except OSError:
        pass
    return None


def run(project):
    p = json.loads(json.dumps(DEFAULTS))
    for k, v in (project or {}).items():
        p[k] = v
    from_lib = {}
    if p.get('country'):
        lib = country_values(p['country'])
        if lib:
            for k, lk in (('currency', 'Currency'), ('fx', 'Currency per USD'), ('ef', 'Factor CLIMB uses')):
                if k not in (project or {}) and lib.get(lk) not in (None, ''):
                    p[k] = lib[lk] if k == 'currency' else float(lib[lk])
                    from_lib[k] = f"{p[k]} (Library, {lib['Country']}" + (f": {lib.get('Source of the factor used')})" if k == 'ef' else ')')
    fu = str(p.get('fuel') or '').lower()
    if fu in FUELS:
        for k, v in zip(('efd', 'ch4f', 'n2of'), FUELS[fu]):
            if k != 'efd' or k not in (project or {}):   # as in the online tool: CH4 and N2O always from the fuel's IPCC defaults
                p[k] = v
    if p['pyear'] in (None, ''):
        import datetime
        p['pyear'] = datetime.date.today().year
    if p['start'] in (None, ''):
        p['start'] = p['pyear']
    g = lambda k: num(p[k])
    life = int(round(g('life')))

    C = {}
    # Calculations sheet: capital cost at base-year prices
    C['main'] = g('size') * g('uc')
    C['main2'] = C['main'] + g('comps')
    C['capex0'] = C['main2'] * (1 + g('des') + g('cont') + g('tax')) + g('coth')
    # income and savings
    C['kwhcalc'] = g('pvkwp') * g('pvy')
    C['kwh'] = g('kwhtyped') if g('kwhtyped') > 0 else C['kwhcalc']
    C['savE'] = C['kwh'] * g('tariff')
    C['savF'] = g('fuelL') * g('fuelP')
    C['sav0'] = C['savE'] + C['savF'] + g('soth')
    C['rev0'] = g('rq') * g('rp') + g('roth')
    # running costs
    C['upk'] = C['capex0'] * g('mnt')
    C['stf'] = g('staff') * g('sal') * 12 * (1 + g('oncost'))
    C['elu'] = g('kwhu') * g('tariff')
    C['om0'] = C['upk'] + C['stf'] + C['elu'] + g('ooth')
    # greenhouse gas cut a year
    C['gGrid'] = (C['kwh'] - g('kwhu') * (1 - g('reu'))) * g('ef') / 1000
    C['gCO2'] = g('fuelL') * g('efd') / 1000
    C['gCH4'] = g('fuelL') * g('ch4f') / 1000 * g('gwpch4')
    C['gN2O'] = g('fuelL') * g('n2of') / 1000 * g('gwpn2o')
    C['ghg'] = C['gGrid'] + C['gCO2'] + C['gCH4'] + C['gN2O'] + g('goth')
    # wider benefits
    C['loss'] = g('expv') * g('dmg') * g('prob') * g('red')
    C['wid'] = C['loss'] + g('woth')
    # moving prices to the start year
    C['escY'] = min(30, max(0, g('start') - g('pyear')))
    C['fc'] = (1 + g('gC')) ** C['escY']
    C['fr'] = (1 + g('gR')) ** C['escY']
    C['capex'] = C['capex0'] * C['fc']
    C['repl'] = g('repl') * C['fc']
    C['om'] = C['om0'] * C['fc']
    C['inflow'] = (C['sav0'] + C['rev0']) * C['fr']
    C['rev'] = C['rev0'] * C['fr']
    C['sav'] = C['sav0'] * C['fr']
    C['surplus'] = C['inflow'] - C['om']
    cval = round(g('cvalusd') * g('fx'))  # Excel ROUND(x,0): halves away from zero
    if abs(g('cvalusd') * g('fx') - math.floor(g('cvalusd') * g('fx')) - 0.5) < 1e-12:
        cval = math.floor(g('cvalusd') * g('fx')) + 1
    C['cval'] = cval

    # Cash flow sheet, years 0 to 30
    rows = []
    for y in range(31):
        op = 1 if 0 < y <= life else 0
        df = 1 / (1 + g('dr')) ** y
        edf = 1 / (1 + g('edr')) ** y
        cap = C['capex'] if y == 0 else (C['repl'] if (g('replyr') > 0 and y == g('replyr')) else 0)
        inc = op * C['inflow'] * (1 + g('gR')) ** (y - 1)
        run_ = op * C['om'] * (1 + g('gC')) ** (y - 1)
        net = inc - run_ - cap
        ghg = op * C['ghg']
        soc = op * (ghg * cval + C['wid'])
        rows.append({'year': y, 'op': op, 'df': df, 'edf': edf, 'capital': cap, 'income': inc, 'running': run_, 'net': net,
                     'disc_net': net * df, 'ghg': ghg, 'society': soc, 'eben': (inc + soc) * edf, 'ecost': (cap + run_) * edf,
                     'enet': net + soc, 'ghg_disc': ghg * df, 'run_disc': run_ * df, 'cap_disc': cap * df,
                     'grow_disc': op * (1 + g('gR')) ** (y - 1) * df, 'op_disc': op * df})
    cum = cumd = 0
    for r in rows:
        cum += r['net']; cumd += r['disc_net']; r['cum'] = cum; r['cum_disc'] = cumd; r['neg'] = 1 if cumd < 0 else 0
    T = {k: sum(r[k] for r in rows) for k in ['ghg', 'eben', 'ecost', 'ghg_disc', 'run_disc', 'cap_disc', 'grow_disc', 'op_disc', 'disc_net', 'neg']}

    R = {}
    R['capex'] = C['capex']; R['inflow'] = C['inflow']; R['om'] = C['om']; R['surplus'] = R['inflow'] - R['om']
    R['crr'] = R['inflow'] / R['om'] if R['om'] > 0 else 'n/a'
    R['support'] = max(0, R['om'] - R['inflow'])
    R['npv'] = T['disc_net']
    v = irr([r['net'] for r in rows]); R['irr'] = v if v is not None else 'Below 0% or not found'
    R['payback'] = 'Never' if R['surplus'] <= 0 else R['capex'] / R['surplus']
    R['dpay'] = 'Not within life' if rows[30]['cum_disc'] < 0 else T['neg']
    R['breakeven'] = (T['run_disc'] + T['cap_disc']) / T['grow_disc'] if T['grow_disc'] > 0 else 'n/a'
    R['vgf'] = max(0, -R['npv'])
    R['vgfp'] = R['vgf'] / R['capex'] if R['capex'] > 0 else 'n/a'
    R['lcoe'] = (T['run_disc'] + T['cap_disc']) / (g('out') * T['op_disc']) if g('out') > 0 and T['op_disc'] > 0 else 'n/a'
    R['ghg'] = C['ghg']; R['ghglife'] = T['ghg']
    R['cpt'] = -R['npv'] / T['ghg_disc'] if (R['ghg'] > 0 and T['ghg_disc'] > 0) else 'n/a'
    R['enpv'] = T['eben'] - T['ecost']
    v = irr([r['enet'] for r in rows]); R['eirr'] = v if v is not None else 'Below 0% or not found'
    R['bcr'] = T['eben'] / T['ecost'] if T['ecost'] > 0 else 'n/a'
    R['wid'] = C['wid']; R['jobs'] = p['jobs']
    R['reading'] = ('Add the capital cost to see results' if R['capex'] == 0 else 'Pays for itself' if R['npv'] > 0
                    else 'Good for society, needs a grant' if R['enpv'] > 0 else 'Needs a rethink')
    R['whatif'] = {'Capital cost 20% higher': -0.2 * T['cap_disc'], 'Capital cost 20% lower': 0.2 * T['cap_disc'],
                   'Income and savings 20% higher': 0.2 * R['inflow'] * T['grow_disc'],
                   'Income and savings 20% lower': -0.2 * R['inflow'] * T['grow_disc'],
                   'Running costs 20% higher': -0.2 * T['run_disc'], 'Carbon credits sold at 100 a tonne': 100 * T['ghg_disc']}

    # Funding options sheet
    opts = []
    mind = g('mindscr'); cityrev = num(p['cityrev'], 0)
    for o in p['options'][:3]:
        gs, ls, rt, tn = num(o.get('g')), num(o.get('l')), o.get('r'), int(round(num(o.get('t'), 10)))
        rate = num(rt)
        O = {'name': o.get('name', ''), 'instr': o.get('instr', ''), 'g': gs, 'l': ls, 'r': rate, 't': tn}
        O['grant'] = R['capex'] * gs; O['loan'] = R['capex'] * ls; O['own'] = R['capex'] * (1 - gs - ls)
        sched = []; close = None; eq = [-O['own']]
        for y in range(1, 31):
            opn = O['loan'] if y == 1 else close
            it = opn * rate
            pr = O['loan'] / tn if y <= tn else 0
            close = round(opn - pr)  # the workbook rounds the balance to whole units each year
            ds = it + pr
            cfi = rows[y]['income'] - rows[y]['running']
            dscr = cfi / ds if ds > 1 else None
            sched.append({'year': y, 'owed_start': opn, 'interest': it, 'principal': pr, 'owed_end': close, 'repayment': ds, 'dscr': dscr,
                          'topup': max(0, ds - cfi), 'owner_cash': cfi - rows[y]['capital'] - ds})
            eq.append(cfi - rows[y]['capital'] - ds)
        ds_list = [s['dscr'] for s in sched if s['dscr'] is not None]
        O['minD'] = 'No loan' if O['loan'] == 0 else (min(ds_list) if ds_list else 0)
        O['maxDs'] = max(s['repayment'] for s in sched)
        O['avgDs'] = sum(s['repayment'] for s in sched if s['year'] <= tn) / tn if O['loan'] > 0 else 'No loan'
        O['cap'] = max(0, R['surplus'] / mind * tn if rate == 0 else R['surplus'] / mind * (1 - (1 + rate) ** (-tn)) / rate)
        O['within'] = 'No loan' if O['loan'] == 0 else ('Yes' if O['loan'] <= O['cap'] else 'No')
        O['afford'] = O['maxDs'] / cityrev if cityrev > 0 else 'add city revenue'
        O['gap'] = max(0, R['vgf'] - O['grant'])
        v = irr(eq); O['eirr'] = v if v is not None else 'n/a'
        if O['loan'] == 0:
            O['reading'] = 'No loan to repay'; O['works'] = 'No loan'
        elif rt in (None, ''):
            O['reading'] = 'Enter the interest rate for this loan'; O['works'] = 'Yes' if O['minD'] >= mind else 'No'
        else:
            ok = O['minD'] >= mind
            O['reading'] = 'The surplus repays the loan' if ok else 'Repayments need city budget or more grant'; O['works'] = 'Yes' if ok else 'No'
        O['schedule'] = sched
        dr_ = g('dr')
        O['interest_total'] = sum(s['interest'] for s in sched)
        O['city_npv'] = sum(f / (1 + dr_) ** i for i, f in enumerate(eq))
        O['topup_years'] = sum(1 for s in sched if s['topup'] > 1)
        O['topup_total'] = sum(s['topup'] for s in sched)
        O['own_share_of_rev'] = O['own'] / cityrev if cityrev > 0 else None
        opts.append(O)
    # most suitable: of the options that work, the smallest grant, then the smallest own funds
    gw = [o['grant'] for o in opts if o['works'] != 'No']
    best = None
    if gw:
        ming = min(gw)
        ow = [o for o in opts if o['works'] != 'No' and o['grant'] == ming]
        mino = min(o['own'] for o in ow)
        for o in opts:
            o['best'] = (o in ow and o['own'] == mino)
        best = next(o['name'] for o in opts if o['best'])
    else:
        for o in opts:
            o['best'] = False
    R['best'] = best if best else 'None of the options passes the loan test'

    # funding fit questions and routes
    q4 = 'Yes' if (p.get('adaptation') in (True, 'Yes', 'yes') or C['inflow'] <= 0 or (C['wid'] > 0 and C['wid'] >= C['inflow'])) else 'No'
    pp = p.get('private_partner') or 'Not sure'
    fit = {'Does it earn money directly, such as fares, fees or tariffs?': 'Yes' if C['rev'] > 0 else 'No',
           "Does it cut the city's own bills, such as power or fuel?": 'Yes' if C['sav'] > 0 else 'No',
           'After running costs, is money left each year to repay a loan?': 'Yes' if R['surplus'] > 0 else 'No',
           'Are the benefits mainly public, such as safety, health or avoided losses?': q4,
           'Could a private company build or run it, paid from its income or a fee?': pp}
    usd = R['capex'] / g('fx') if g('fx') else 0
    routes = []
    if R['surplus'] > 0 and C['inflow'] > 0: routes.append('Loan or green loan: repaid from the yearly surplus. Check the loan test above.')
    if R['npv'] <= 0 and R['surplus'] > 0: routes.append('Grant plus a low-interest loan: a grant closes the gap and the surplus repays the loan.')
    if q4 == 'Yes' and R['surplus'] <= 0: routes.append("Grant plus the city's own funds: with no surplus to repay a loan.")
    if pp in ('Yes', 'Maybe'): routes.append('Public-private partnership (PPP) or energy services company.')
    if usd < 5000000: routes.append('Bundle it with similar small projects: under 5 million USD it may be too small for many lenders.')
    if usd > 50000000 and R['surplus'] > 0: routes.append('Municipal or green bond: large enough for a bond if the city has a credit rating.')
    if 0 < usd < 250000: routes.insert(0, "City's own budget, or a scheme grant or subsidy: usually the simplest way to pay for a project this small.")
    if not routes: routes.append("Grant plus the city's own funds: the figures so far show no clear way to repay a loan.")

    # size of the project, and whether a loan is worth it (a plugin rule of thumb, not a workbook formula)
    share = R['capex'] / cityrev if cityrev > 0 else None
    if R['capex'] <= 0:
        size_note = ''
    elif usd < 250000:
        size_note = (f"Small project: about {usd:,.0f} USD" + (f", {share*100:.2f}% of the city's yearly revenue" if share is not None else '') +
                     ". At this size a loan of its own is rarely worth the paperwork, fees and interest: lenders seldom lend this little, and the city "
                     "can usually pay from its own budget, a scheme grant or subsidy, or a pay-per-unit contract with a developer (RESCO or PPA, no upfront cost). "
                     "A loan makes sense only if it is bundled with similar projects.")
    elif usd < 5000000:
        size_note = (f"Mid-sized project: about {usd:,.0f} USD. Under 5 million USD it may be too small for many lenders on its own: "
                     "bundle it with similar projects for a loan, or compare with the city's own budget and grants.")
    else:
        size_note = f"Large enough for a loan on its own: about {usd:,.0f} USD."
    R['size_note'] = size_note

    # Screening sheet
    scores = {}
    for c in CRITERIA:
        scores[c] = (3 if R['npv'] > 0 else 2 if R['enpv'] > 0 else 1) if c == 'Financial viability' else (p['scores'] or {}).get(c)
    total = sum(v for v in scores.values() if isinstance(v, (int, float)))
    unscored = sum(1 for v in scores.values() if v in (None, ''))
    sig = {'Earns income or saves money': R['inflow'] > 0,
           'Covers its running costs': R['surplus'] > 0,
           'Pays for itself, or a grant of 30% or less closes the gap': R['npv'] >= 0 or (isinstance(R['vgfp'], float) and R['vgfp'] <= 0.3),
           'At least one funding option repays its loan': any(o['works'] == 'Yes' for o in opts),
           'Climate benefit is measured': R['ghg'] > 0 or R['wid'] > 0,
           'Start date and owner set': p['start'] not in (None, '') and bool(p.get('owner'))}
    nsig = sum(sig.values())
    screening = {'scores': scores, 'total': total, 'out_of': 24, 'unscored': unscored,
                 'signals': {k: ('Yes' if v else 'Not yet') for k, v in sig.items()}, 'signals_met': nsig,
                 'bankability': 'Strong' if nsig >= 5 else 'Moderate' if nsig >= 3 else 'Weak'}
    return {'given': sorted((project or {}).keys()), 'from_library': from_lib, 'inputs': p, 'calc': C, 'results': R, 'cashflow': rows, 'options': opts, 'funding_fit': fit, 'routes': routes,
            'capex_usd': usd, 'screening': screening, 'comparison': compare(opts, R)}


def compare(opts, R):
    """Plain-words comparison of the three funding options for the city."""
    rows = [{'name': o['name'], 'upfront_city': o['own'], 'grant': o['grant'], 'loan': o['loan'], 'interest_total': o['interest_total'],
             'city_npv': o['city_npv'], 'return_on_own': o['eirr'], 'lowest_dscr': o['minD'], 'loan_test': o['reading'],
             'topup_years': o['topup_years'], 'best': o.get('best', False)} for o in opts]
    lines = []
    if not opts or R['capex'] <= 0:
        return {'rows': rows, 'lines': lines}
    hi = max(opts, key=lambda o: o['city_npv'])
    mo = min(o['own'] for o in opts)
    lo_up = ' and '.join(o['name'] for o in opts if abs(o['own'] - mo) < 1)
    lines.append(f"Best value for the city over the life (highest NPV of the city's own cash): {hi['name']}" +
                 (' (only if that grant is actually available).' if hi['grant'] > 0 else '.'))
    lines.append(f"Least money from the city at the start: {lo_up}.")
    for o in opts:
        if o['loan'] > 0:
            lines.append(f"{o['name']}: pays {o['interest_total']:,.0f} in interest over {o['t']} years; " +
                         ('the surplus repays it.' if o['works'] == 'Yes' else f"the city tops up repayments in {o['topup_years']} years."))
    rec = ''
    best = next((o for o in opts if o.get('best')), None)
    if R.get('size_note', '').startswith('Small'):
        noloan = [o for o in opts if o['loan'] == 0]
        own = next((o for o in noloan if o['grant'] == 0), None)
        gr = max((o for o in noloan if o['grant'] > 0), key=lambda o: o['city_npv'], default=None)
        if own or gr:
            rec = ('For a project this small, pay from the city budget' + (f" ({own['name']})" if own else '') +
                   (f", or use {gr['name']} if a scheme grant or subsidy is confirmed" if gr else '') + '. ')
            if best and best['loan'] > 0:
                rec += (f"CLIMB's rule picks {best['name']} because the surplus repays it and it asks the least money from the city at the start, "
                        f"but the loan adds {best['interest_total']:,.0f} of interest and a lender's paperwork for a small amount.")
    elif best:
        if best['loan'] > 0:
            rec = f"{best['name']}: the surplus repays its loan and it needs the smallest grant of the options that work (CLIMB's rule)."
        else:
            rec = f"{best['name']}: it needs no loan, so there is nothing to repay, and it needs the smallest grant of the options that work (CLIMB's rule)."
    if R['npv'] < 0 and rec:
        gap = R.get('vgf', 0)
        rec += (f" The project does not pay for itself: about {gap:,.0f} in grant (in today's value) is needed to break even, so look for a grant or scheme "
                "that covers that gap, cut its costs, or add income before choosing how to borrow.") if gap > 0 else ''
    return {'rows': rows, 'lines': lines, 'recommendation': rec}


# ---------------------------------------------------------------- output
def fm(x, d=0):
    if isinstance(x, str) or x is None:
        return str(x)
    return f"{x:,.{d}f}"


def pc(x):
    return x if isinstance(x, str) else f"{x * 100:.2f}%"


def summary(out):
    p, C, R, S = out['inputs'], out['calc'], out['results'], out['screening']
    cur = p.get('currency') or ''
    L = []
    L.append(f"CLIMB screening: {p.get('name') or 'project'}")
    L.append(f"What the screen says: {R['reading']}")
    L.append('')
    L.append('Financial viability')
    L += [f"- Total project cost (start year {int(num(p['start']))}): {fm(R['capex'])} {cur}",
          f"- Income and savings a year (year 1): {fm(R['inflow'])} {cur}",
          f"- Running costs a year (year 1): {fm(R['om'])} {cur}",
          f"- Operating surplus, year 1: {fm(R['surplus'])} {cur}",
          f"- Cost recovery: {fm(R['crr'], 2)} times",
          f"- NPV at {pc(num(p['dr']))}: {fm(R['npv'])} {cur}",
          f"- IRR: {pc(R['irr'])}",
          f"- Simple payback: {fm(R['payback'], 2)} years; discounted payback: {fm(R['dpay'])} years",
          f"- Break-even income, year 1: {fm(R['breakeven'])} {cur}",
          f"- Grant needed to break even: {fm(R['vgf'])} {cur} ({pc(R['vgfp'])} of the cost)",
          f"- Levelised cost per unit of output: {fm(R['lcoe'], 3)}"]
    L.append('')
    L.append('Climate and development benefits')
    if p.get('adaptation') in (True, 'Yes', 'yes') and not R['ghg']:
        L += [f"- Avoided losses a year: {fm(R['wid'])} {cur} (an adaptation project is valued by the losses it avoids, not by emissions)"]
    else:
        L += [f"- Greenhouse gas cut: {fm(R['ghg'], 1)} tCO2e a year; {fm(R['ghglife'], 1)} tCO2e over the life",
              f"- Cost per tonne CO2e: {fm(R['cpt'])} {cur} (below 0 means it saves money for each tonne cut)"]
    L += [
f"- Economic NPV at {pc(num(p['edr']))}: {fm(R['enpv'])} {cur}; economic IRR {pc(R['eirr'])}; benefit-cost ratio {fm(R['bcr'], 2)}",
          f"- Wider benefits a year: {fm(R['wid'])} {cur}; jobs to build it: {fm(R['jobs'])} job-years"]
    L.append('')
    L.append('Funding options (shares of the start-year capital cost)')
    for o in out['options']:
        mk = '  <- CLIMB rule pick' if o.get('best') else ''
        L.append(f"- {o['name']}: grant {fm(o['grant'])}, loan {fm(o['loan'])} at {pc(o['r'])} over {o['t']} years, own funds {fm(o['own'])}. "
                 f"Lowest DSCR {fm(o['minD'], 2)}; highest repayment {fm(o['maxDs'])}; largest loan it can carry {fm(o['cap'])}. "
                 f"Loan test: {o['reading']}. Return on own funds {pc(o['eirr'])}.{mk}")
    L.append(f"- Most suitable option (CLIMB rule: of the options whose loan the surplus repays, the smallest grant, then the smallest own funds): {R['best']}")
    L.append('')
    L.append('Comparing the funding options for the city')
    for r in out['comparison']['rows']:
        L.append(f"- {r['name']}: city pays {fm(r['upfront_city'])} {cur} at the start; grant {fm(r['grant'])}; loan {fm(r['loan'])}; "
                 f"interest over the loan {fm(r['interest_total'])}; NPV of the city's own cash {fm(r['city_npv'])} {cur}; "
                 f"return on the city's own money {pc(r['return_on_own'])}; loan test: {r['loan_test']}")
    L += ['- ' + x for x in out['comparison']['lines']]
    if out['comparison'].get('recommendation'):
        L.append('- Recommendation: ' + out['comparison']['recommendation'])
    if R.get('size_note'):
        L.append('- ' + R['size_note'])
    L.append('')
    L.append('Routes that usually suit a project like this')
    L += ['- ' + r for r in out['routes']]
    L.append('')
    L.append('What if? Change in NPV')
    L += [f"- {k}: {fm(v)} {cur}" for k, v in R['whatif'].items()]
    L.append('')
    L.append(f"Screening score: {fm(S['total'])} of 24 ({S['unscored']} criteria not scored yet). Bankability: {S['bankability']} ({S['signals_met']} of 6 signals)")
    L += [f"- {k}: {v}" for k, v in S['signals'].items()]
    L.append('')
    L.append('Inputs used (non-zero), * = CLIMB default because it was not given')
    given = set(out.get('given', []))
    skip = {'options', 'scores', 'name', 'currency'}
    for k, v in p.items():
        if k in skip or v in (None, '', 0, False) or (isinstance(v, float) and v == 0):
            continue
        fl = out.get('from_library', {})
        L.append(f"- {k}: {fl[k] if k in fl else v}{' *' if k not in given and k in DEFAULTS and k not in fl else ''}")
    L.append('')
    L.append('Screening-level results for early discussion only. Not financial, investment or legal advice. Check against the CLIMB Excel workbook.')
    return '\n'.join(L)


def html(out, path):
    """Write the interactive results page (assets/results_template.html filled with this project's figures)."""
    p, R, rows, S = out['inputs'], out['results'], out['cashflow'], out['screening']
    num_ = lambda x: x if isinstance(x, (int, float)) and not isinstance(x, bool) else str(x)
    sums = {'cap': sum(r['capital'] * r['df'] for r in rows), 'inc': sum(r['income'] * r['df'] for r in rows),
            'run': sum(r['running'] * r['df'] for r in rows), 'ghg': sum(r['ghg'] * r['df'] for r in rows),
            'capE': sum(r['capital'] * r['edf'] for r in rows), 'incE': sum(r['income'] * r['edf'] for r in rows),
            'runE': sum(r['running'] * r['edf'] for r in rows), 'ghgE': sum(r['ghg'] * r['edf'] for r in rows)}
    best = next((o for o in out['options'] if o.get('best')), None)
    given = set(out.get('given', [])); fl = out.get('from_library', {})
    defs = [f"{k}: {v}" for k, v in p.items() if k in DEFAULTS and k not in given and k not in fl
            and k not in ('name', 'city', 'country', 'sector', 'action', 'owner', 'options', 'scores', 'currency', 'adaptation', 'private_partner')
            and v not in (None, '', 0)]
    if not any(k in given for k in ('options',)):
        defs.append('funding options: the three CLIMB default options')
    data = {'name': p.get('name'), 'city': p.get('city'), 'country': p.get('country'), 'start': p.get('start'), 'life': p.get('life'),
            'currency': p.get('currency'), 'dr': num(p['dr']),
            'r': {k: num_(R[k]) for k in ('capex', 'npv', 'irr', 'payback', 'vgf', 'cpt', 'enpv', 'ghg', 'best')},
            'bestDscr': (f"{best['minD']:.2f}" if best and isinstance(best['minD'], float) else (best['minD'] if best else 'n/a')),
            'sums': sums, 'cf': [{'year': r['year'], 'net': r['net'], 'cum': r['cum']} for r in rows if r['year'] <= int(round(num(p['life'])))],
            'opts': [{k: num_(o[k]) for k in ('name', 'grant', 'loan', 'own', 'r', 't', 'minD', 'reading')} | {'best': bool(o.get('best'))} for o in out['options']],
            'sc': {k: S[k] for k in ('signals', 'signals_met', 'bankability', 'total', 'unscored')}, 'routes': out['routes'], 'defaults': defs}
    tpl = open(os.path.join(HERE, '..', 'assets', 'results_template.html'), encoding='utf-8').read()
    js = json.dumps(data).replace('</', '<\\/')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(tpl.replace('/*CLIMB_DATA*/null', js))


EXAMPLE = os.path.join(HERE, '..', 'examples', 'sample_solar.json')
EXPECTED = os.path.join(HERE, '..', 'examples', 'sample_solar_expected.json')


def check():
    """Compare the sample example with its stored values (made from the CLIMB workbook formulas)."""
    ex = json.load(open(EXAMPLE))
    exp = json.load(open(EXPECTED))
    out = run(ex['inputs'])
    R, C, S, O = out['results'], out['calc'], out['screening'], out['options']
    got = {'capex0': C['capex0'], 'capex': R['capex'], 'kwh': C['kwh'], 'inflow': R['inflow'], 'om': R['om'], 'surplus': R['surplus'],
           'crr': R['crr'], 'npv': R['npv'], 'irr': R['irr'], 'payback': R['payback'], 'dpay': R['dpay'], 'breakeven': R['breakeven'],
           'vgf': R['vgf'], 'ghg': R['ghg'], 'ghgLife': R['ghglife'], 'cpt': R['cpt'], 'enpv': R['enpv'], 'eirr': R['eirr'], 'bcr': R['bcr'],
           'score': S['total'], 'bankn': S['signals_met'], 'reading': R['reading'], 'bestname': R['best'], 'banklev': S['bankability']}
    for k, o in enumerate(O):
        for a, b in [('grant', 'grant'), ('loan', 'loan'), ('own', 'own'), ('cap', 'cap'), ('eirr', 'eirr'), ('minD', 'minD'), ('maxDs', 'maxDs')]:
            got[f'o{k}{a}'] = o[b]
    n = ok = 0
    for key, (label, want) in exp['values'].items():
        n += 1; have = got[key]
        if isinstance(want, str):
            same = have == want
        else:
            same = isinstance(have, (int, float)) and abs(have - want) <= max(0.01, abs(want) * 1e-6)
        ok += same
        print(f"{'Yes  ' if same else 'CHECK'} {label}: stored {want}  plugin {have}")
    print(f"\n{ok} of {n} match the stored check values.")
    return ok == n


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--check' in a:
        sys.exit(0 if check() else 1)
    if '--example' in a:
        proj = json.load(open(EXAMPLE))['inputs']
    elif a and not a[0].startswith('--'):
        proj = json.load(open(a[0]))
        proj = proj.get('inputs', proj)
    else:
        print(__doc__); sys.exit(1)
    out = run(proj)
    if '--cashflow' in a:
        path = a[a.index('--cashflow') + 1]
        import csv
        cols = ['year', 'capital', 'income', 'running', 'net', 'cum', 'df', 'disc_net', 'cum_disc', 'ghg', 'society']
        with open(path, 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['Year', 'Capital and replacement', 'Income and savings', 'Running costs', 'Net cash flow', 'Cumulative',
                                           'Discount factor', 'Discounted net cash flow', 'Cumulative discounted', 'GHG cut (tCO2e)', 'Value to society'])
            for r in out['cashflow']:
                w.writerow([r[c] for c in cols])
    if '--html' in a:
        html(out, a[a.index('--html') + 1])
        print(f"Interactive results page saved: {a[a.index('--html') + 1]}")
    if '--json' in a:
        print(json.dumps(out, indent=1, default=str))
    else:
        print(summary(out))
