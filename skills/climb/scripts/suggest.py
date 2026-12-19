#!/usr/bin/env python3
"""Suggest every input for a project from the CLIMB Library, so the user only confirms or changes values.

Use:
  python3 suggest.py --action "Rooftop solar PV" --country India --size 30 --out project.json
  options: --city Pune --name "30 kWp rooftop solar on municipal buildings" --start 2027 --owner "..." --cityrev 50000000000

It prints a table: each value, what it is, and where it comes from (Library row, CLIMB default or worked out),
then the values still needed from the user, and writes project.json for climb_model.py and climb_workspace.py.
Funding options are chosen to fit the project's size and whether it earns money, then compared.
"""
import argparse, csv, datetime, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, '..', 'references', 'library')
sys.path.insert(0, HERE)
import climb_model as cm
import helpers, mylib

# electricity prices the online tool uses by country: price, currency, source
ELEC = {'India': (8.325, 'INR', 'Commercial tariff range 6.5 to 10.15 INR per kWh (Author Research), midpoint'),
        'Malaysia': (0.454, 'MYR', 'Energy Commission: average base tariff 45.40 sen per kWh, Peninsular Malaysia, from July 2025')}
FIN = {}


def rows(name):
    with open(os.path.join(LIB, name), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


MYLIB = None  # path given with --mylib
SHARED = None  # the shared CLIMB Library from the connector, given with --shared


def find_action(words):
    shared = mylib.load(SHARED)[0].get('actions', []) if SHARED and os.path.isfile(SHARED) else []
    acts = mylib.load(MYLIB)[0].get('actions', []) + shared + rows('actions.csv')
    w = words.strip().lower()
    exact = [r for r in acts if r['Climate action'].strip().lower() == w]
    if exact:
        return exact[0], []
    ws = w.split()
    hits = [r for r in acts if all(x in (r['Climate action'] + ' ' + r['Sector']).lower() for x in ws)]
    hits.sort(key=lambda r: len(r['Climate action']))
    return (hits[0] if len(hits) == 1 else None), hits[:10]


def per_usd(cur):
    if cur.upper() == 'USD':
        return 1.0
    for r in rows('grid_and_fx.csv'):
        if r['Currency'].upper() == cur.upper() and r['Currency per USD']:
            return float(r['Currency per USD'])
    return None


def fin_rate(instr):
    if not FIN:
        for r in rows('finance.csv'):
            FIN[r['Instrument']] = r
    r = FIN.get(instr) or {}
    return cm.num(r.get('Typical interest rate')), int(cm.num(r.get('Typical tenor (years)'), 10))


def option(name, g, l, instr):
    r, t = fin_rate(instr) if l else (0, 10)
    return {'name': name, 'g': g, 'l': l, 'instr': instr if l else 'None (not used)', 'r': r, 't': t}


def pick_options(capex_usd, earns):
    """Three options that fit the project (the plugin's rule, explained in references/funding.md)."""
    if not earns:
        return [option('Grant + city budget', 0.5, 0, ''), option('Grant + concessional loan', 0.3, 0.5, 'Concessional finance or low-cost project debt'),
                option("City's own budget", 0, 0, '')], 'public benefit, no income to repay a loan'
    if capex_usd < 250000:
        return [option("City's own budget", 0, 0, ''), option('Scheme grant or subsidy (30%) + city budget', 0.3, 0, ''),
                option('Green loan, bundled with similar projects', 0, 0.8, 'Green loan with interest subsidy')], 'small project that earns or saves money'
    if capex_usd < 5000000:
        return [option("City's own budget", 0, 0, ''), option('Green loan', 0, 0.8, 'Green loan with interest subsidy'),
                option('30% grant + concessional loan', 0.3, 0.5, 'Concessional finance or low-cost project debt')], 'mid-sized project that earns or saves money'
    return [option('Green loan', 0, 0.8, 'Green loan with interest subsidy'), option('30% grant + concessional loan', 0.3, 0.5, 'Concessional finance or low-cost project debt'),
            option('Municipal green bond', 0, 0.8, 'Green bond (municipal issuance)')], 'large project that earns or saves money'


def suggest(a):
    row, hits = find_action(a.action)
    if row is None:
        return None, hits
    lib = cm.country_values(a.country) if a.country else None
    cur = lib['Currency'] if lib else (a.currency or 'USD')
    fx = float(lib['Currency per USD']) if lib and lib['Currency per USD'] else (per_usd(cur) or 1.0)
    year = datetime.date.today().year
    P, SRC, NEED = {}, {}, []

    def put(k, v, src):
        P[k] = v; SRC[k] = src

    put('name', a.name or f"{row['Climate action']}{' (' + f'{a.size:,g}' + ' ' + row['Unit of size'] + ')' if a.size else ''}", 'your project name')
    put('sector', row['Sector'], 'Library: actions')
    put('action', row['Climate action'], 'Library: actions')
    if a.city:
        put('city', a.city, 'you')
    if a.country:
        put('country', lib['Country'] if lib else a.country, 'you')
    if a.owner:
        put('owner', a.owner, 'you')
    put('start', a.start or year + 1, 'you' if a.start else 'suggested: next year (change if you know the start year)')
    put('pyear', year, 'CLIMB: prices are this year\'s, moved to the start year')
    k_ = (a.start or year + 1) - year
    SRC['term'] = ('Short term' if k_ <= 3 else 'Medium term' if k_ <= 7 else 'Long term') + \
        ' (CLIMB: starts within 3 years = short, 4 to 7 = medium, later = long; set by the start year)'
    put('life', int(cm.num(row['Life (years)'], 20)), f"Library: {row['Climate action']}, years it runs after it is built (not the build time)")
    put('build_months', 12, 'Assumption: CLIMB counts about one year (year 0) to build; change it if the city knows the months')
    put('mnt', cm.num(row['Upkeep (% of capital cost a year)'], 0.02), 'Library: upkeep for this action, share of the capital cost a year')
    if lib:
        SRC['currency'] = f"Library: {lib['Country']} ({cur}, {fx:g} per USD)"
        SRC['ef'] = f"Library: {lib['Country']} grid factor {lib['Factor CLIMB uses']} tCO2e per MWh ({lib['Source of the factor used']})"
    item = row['Priced with (Unit costs sheet)']
    uc_row = next((r for r in rows('unit_costs.csv') if r['Item'] == item), None)
    put('unit', row['Unit of size'], 'Library: unit of size')
    if a.size:
        put('size', a.size, 'you')
    else:
        NEED.append(f"size: how many {row['Unit of size']} (the size of the project)")
    price = cm.num(uc_row['Price CLIMB uses (middle of the range)']) if uc_row else 0
    if uc_row and price > 0:
        pc_ = uc_row['Currency']
        f1 = per_usd(pc_)
        conv = price / f1 * fx if f1 else price
        note = f"Library: {item}, {price:,.2f} {pc_} {uc_row['Unit']} ({uc_row['Source']})"
        if pc_.upper() != cur.upper():
            note += f", converted to {cur} at Library rates"
        if 'Example value' in uc_row['Source'] or 'Assumption' in uc_row['Source']:
            note += '. Placeholder: replace with a local quote'
        put('uc', round(conv, 2), note)
    else:
        NEED.append(f"unit cost: price {(uc_row or {}).get('Unit', 'per unit')} for {item} in {cur} (the Library has no price; use a quotation, the DPR or the schedule of rates)")
    put('des', 0.08, 'CLIMB default: design and supervision 8% of the works')
    put('cont', 0.10, 'CLIMB default: contingency 10%')
    put('tax', 0, 'CLIMB default: taxes 0% (add GST or VAT if the price excludes it)')
    income = row['Income it can earn']
    earns = not income.lower().startswith(('none', 'usually none'))
    # electricity
    elec = 'electric' in income.lower() or 'energy' in income.lower() or item in ('Solar PV, installed', 'Wind power, installed')
    if elec:
        e = ELEC.get(lib['Country'] if lib else '')
        if e and e[1] == cur:
            put('tariff', e[0], f"Library: {e[2]}")
        else:
            uc_e = next((r for r in rows('unit_costs.csv') if r['Item'] == 'Grid electricity price'), None)
            if uc_e:
                v = cm.num(uc_e['Price CLIMB uses (middle of the range)']) / (per_usd(uc_e['Currency']) or 1) * fx
                put('tariff', round(v, 3), f"Library has no tariff for this country: India's price converted to {cur}. Replace with the local tariff")
    if item == 'Solar PV, installed' and a.size:
        put('pvkwp', a.size, 'same as the size')
        put('pvy', 1400, 'CLIMB default: 1,400 kWh per kWp a year. Check the Global Solar Atlas for the city (usually 1,100 to 1,700)')
    elif item == 'Wind power, installed' and a.size:
        put('kwhtyped', round(a.size * 8760 * 0.25), 'worked out: size × 8,760 hours × 25% capacity factor (CLIMB default)')
    elif elec:
        NEED.append('electricity saved or generated, kWh a year (from the DPR or an energy audit); the GHG cut is then worked out with the grid factor')
    if 'fuel' in income.lower() or row['Sector'] == 'Transport':
        NEED.append('fuel saved a year, litres (diesel unless you say petrol, CNG or LPG) and its price; the GHG cut is then worked out')
    adapt = 'Adaptation' in row['Type']
    if adapt and a.loss_event:
        put('expv', a.loss_event, 'you: damage in one bad event' + (f' ({a.hazard})' if a.hazard else ''))
        put('dmg', 1, 'the damage figure is already the damage in one event')
    if adapt and a.every:
        put('prob', round(1 / a.every, 4), f'you: a bad event about once every {a.every:g} years, so a {100 / a.every:.0f}% chance in any year')
    if adapt and a.cut:
        put('red', a.cut / 100 if a.cut > 1 else a.cut, 'you: share of that damage the project avoids' + (' (Assumption)' if a.cut_assumed else ''))
    if adapt and not (a.loss_event and a.every and a.cut):
        NEED.append('avoided losses (how an adaptation project is valued, instead of emissions): 1) the hazard (flood, heat, drought, storm or sea level, landslide); '
                    '2) the damage in one bad event, from past events (municipal or state disaster reports, news, insurance claims); '
                    '3) how often a bad event comes: every 2, 5, 10, 25, 50 or 100 years; 4) how much of the damage the project avoids: 25%, 50% or 75%')
    elif not earns and not adapt:
        NEED.append('wider benefits: a yearly value of benefits you already have, such as health or time savings')
    if income.lower().startswith(('fares', 'tipping', 'water tariffs', 'recreation', 'visitor')):
        NEED.append(f"income a year from users (the Library lists: {income}): how many units sold and the price, if any")
    # activity defaults: what the action replaces and what it saves per unit (helpers.py), then My Library
    country = lib['Country'] if lib else a.country
    hname, hfun = helpers.helper_for(row['Climate action'], item)
    got = set()
    if hfun and a.size:
        vals = hfun(a.size, a.h2) if hfun is helpers.h2bus else hfun(a.size)
        inr = per_usd('INR') or 1
        for k, (v, src) in vals.items():
            if k == 'h2kg':
                SRC['h2kg'] = src; P['h2kg'] = v
                continue
            if k.endswith('_inr'):
                k, v = k[:-4], round(v / inr * fx, 2)
                if cur != 'INR':
                    src += f', converted to {cur} at Library rates'
                if k == 'ooth' and P.get('ooth'):
                    v += P['ooth']
            put(k, v, f'Activity default ({hname}): {src}')
            got.add(k)
        if hfun is helpers.h2bus:
            P.pop('tariff', None); SRC.pop('tariff', None)
        if 'fuelL' in got:
            d = helpers.DIESEL.get(country)
            if d and d[1] == cur:
                put('fuelP', d[0], f'Library addition: {d[2]}')
                got.add('fuelP')
            else:
                NEED.append(f'diesel price in {cur} per litre (local pump price); the diesel saved is worked out for you')
    typed = set()   # adaptation figures typed in this chat win over My Library
    if adapt and a.loss_event: typed.add('expv')
    if adapt and a.every: typed.add('prob')
    if adapt and a.cut: typed.add('red')
    shared = mylib.entries_for(row['Climate action'], item, country or '', SHARED, a.city or '') if SHARED and os.path.isfile(SHARED) else []
    mine = mylib.entries_for(row['Climate action'], item, country or '', MYLIB, a.city or '')
    for e in [dict(x, _from='CLIMB shared Library') for x in shared] + [dict(x, _from='My Library') for x in mine]:
        k, v = e['key'], e['value']
        if k in typed:
            continue
        per = k.endswith('_per_unit')
        if per:
            k = k[:-9]
        if isinstance(v, (int, float)) and e.get('currency') and e['currency'].upper() != cur.upper():
            f1 = per_usd(e['currency'])
            if f1:
                v = round(v / f1 * fx, 4)
        if per:
            v = round(v * (a.size or 0), 4)
        src = f"{e['_from']}: {e['source']} ({e.get('date', '')}" + (f", {e['city']}" if e.get('city') else '') + ')' + (' × size' if per else '')
        if k == 'expv' and 'dmg' not in P:
            put('dmg', 1, 'the damage figure is already the damage in one event')
        if k == 'h2ef' and P.get('h2kg'):
            put('goth', round(-P['h2kg'] * v / 1000, 2), src + f': {v} kg CO2e per kg of hydrogen')
            got.add('goth'); continue
        if k == 'h2price' and P.get('h2kg'):
            put('ooth', round(P['h2kg'] * v, 2), src + f': hydrogen at {v} {cur} per kg')
            got.add('ooth'); continue
        if k == 'h2kg':
            P['h2kg'] = v; SRC['h2kg'] = src; continue
        put(k, v, src)
        got.add(k)
    if adapt and {'expv', 'prob', 'red'} <= (got | typed):
        NEED[:] = [n for n in NEED if not n.startswith('avoided losses')]
    if got:
        NEED[:] = [n for n in NEED if not ((n.startswith('electricity saved') and ({'kwhtyped', 'kwhu', 'fuelL'} & got))
                                         or (n.startswith('fuel saved') and 'fuelL' in got)
                                         or (n.startswith('unit cost') and 'uc' in got))]
    if a.cityrev:
        put('cityrev', a.cityrev, 'you: city yearly revenue')
    put('dr', 0.08, 'CLIMB default: discount rate 8%')
    put('edr', 0.09, 'CLIMB default: social discount rate 9% for the economic NPV')
    put('gR', 0.02, 'CLIMB default: income and savings grow 2% a year')
    put('gC', 0.03, 'CLIMB default: costs grow 3% a year')
    put('mindscr', 1.25, "CLIMB default: lender's lowest DSCR 1.25")
    put('cvalusd', 45, 'CLIMB default: value of a tonne of CO2e cut, 45 USD (in your currency at Library rates)')
    put('adaptation', 'Adaptation' in row['Type'] and 'Mitigation' not in row['Type'], f"Library: type {row['Type']}")
    if P['adaptation']:
        SRC['ghgnote'] = ('Not counted: this is an adaptation project, so it is valued by the losses it avoids, not by emissions. '
                          'No emission factor is needed. If it also cuts emissions (for example a pump that uses less power), say so and it will be added.')
    # options that fit the project
    first = cm.run(P)
    capex_usd = first['capex_usd']
    opts, why = pick_options(capex_usd, earns and first['results']['inflow'] > 0 and first['results']['surplus'] > 0)
    put('options', opts, f"chosen for a {why} (about {capex_usd:,.0f} USD)")
    return {'inputs': P, 'sources': SRC, 'needed': NEED, 'library_row': row}, hits


def table(res):
    P, SRC = res['inputs'], res['sources']
    out = cm.run(P)
    p = out['inputs']
    names = {'size': 'Size', 'uc': 'Unit cost', 'des': 'Design and supervision', 'cont': 'Contingency', 'tax': 'Taxes', 'life': 'Life (years it runs)', 'build_months': 'Time to build (months)',
             'mnt': 'Upkeep a year', 'tariff': 'Electricity price', 'pvkwp': 'Solar size (kWp)', 'pvy': 'Solar output per kWp', 'kwhtyped': 'Electricity a year (kWh)',
             'ef': 'Grid emission factor', 'currency': 'Currency', 'start': 'Start year', 'pyear': 'Price year', 'dr': 'Discount rate', 'edr': 'Social discount rate',
             'gR': 'Income growth', 'gC': 'Cost growth', 'mindscr': 'Lowest DSCR lenders accept', 'cvalusd': 'Value of a tonne of CO2e (USD)', 'cityrev': 'City revenue a year', 'term': 'Timing', 'fuel': 'Fuel replaced', 'fuelL': 'Fuel saved a year (litres)', 'fuelP': 'Fuel price per litre', 'kwhu': 'New electricity used a year (kWh)', 'h2kg': 'Hydrogen used a year (kg)', 'goth': 'Other GHG change (tCO2e a year)', 'ooth': 'Other running cost a year',
             'expv': 'Damage in one bad event', 'dmg': 'Share of that damaged', 'prob': 'Chance of a bad event in a year', 'red': 'Share of damage avoided by the project'}
    adapt_only = bool(P.get('adaptation'))
    hide = {'ef', 'cvalusd', 'kwhtyped', 'fuel', 'fuelL', 'fuelP', 'kwhu', 'goth'} if adapt_only else set()
    L = [f"Suggested inputs for: {P['name']}  ({P['sector']} > {P['action']})", '', '| Input | Suggested | Where it comes from |', '|---|---|---|']
    for k in ['size', 'uc', 'des', 'cont', 'tax', 'build_months', 'life', 'mnt', 'tariff', 'pvkwp', 'pvy', 'kwhtyped', 'fuel', 'fuelL', 'fuelP', 'kwhu', 'h2kg', 'goth', 'ooth', 'expv', 'prob', 'red', 'currency', 'ef', 'start', 'term', 'pyear', 'cityrev', 'dr', 'edr', 'gR', 'gC', 'mindscr', 'cvalusd']:
        if k in hide:
            continue
        if k == 'term':
            t_, why_ = SRC['term'].split(' (', 1)
            L.append(f"| {names[k]} | {t_} | {why_[:-1]} |")
            continue
        if k in SRC:
            v = p.get(k, P.get(k))
            if k in ('des', 'cont', 'tax', 'mnt', 'dr', 'edr', 'gR', 'gC', 'prob', 'red'):
                v = f"{cm.num(v) * 100:g}%"
            elif k == 'ef':
                v = f"{cm.num(v):g} tCO2e per MWh"
            elif isinstance(v, float):
                v = f"{v:,.2f}"
            L.append(f"| {names[k]} | {v} | {SRC[k]} |")
    if 'ghgnote' in SRC:
        L.append(f"| Greenhouse gas | Not counted | {SRC['ghgnote']} |")
    if P.get('expv') and P.get('prob') and P.get('red'):
        L.append(f"| Avoided losses a year | {cm.num(P['expv']) * cm.num(P.get('dmg', 1)) * cm.num(P['prob']) * cm.num(P['red']):,.0f} | worked out: damage in one event × share damaged × chance a year × share avoided |")
    L.append('')
    L.append('Funding options to compare (' + SRC['options'] + '):')
    for i, o in enumerate(P['options']):
        L.append(f"  {'ABC'[i]}. {o['name']}: grant {o['g']*100:g}%, loan {o['l']*100:g}%" + (f" at {o['r']*100:g}% over {o['t']} years ({o['instr']}, Library typical terms)" if o['l'] else '') +
                 f", city's own money {max(0, 1 - o['g'] - o['l'])*100:g}%")
    if res['needed']:
        L.append('')
        L.append('Still needed from you (or say "use defaults" to leave them at 0 for now):')
        L += [f"  - {n}" for n in res['needed']]
    R = out['results']
    L.append('')
    L.append(f"First look with these values: capital cost {R['capex']:,.0f} {p.get('currency')}, income and savings {R['inflow']:,.0f} a year, "
             f"NPV {R['npv']:,.0f}, " + (f"avoided losses {R['wid']:,.0f} a year, economic NPV {R['enpv']:,.0f}." if P.get('adaptation') else f"GHG cut {R['ghg']:,.1f} tCO2e a year."))
    L.append('Then: suggest the seven screening scores (1 to 3) with a reason each and ask the user to confirm them before making the concept note.')
    return '\n'.join(L)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--action', required=True); ap.add_argument('--country', default='')
    ap.add_argument('--size', type=float, default=0); ap.add_argument('--city', default=''); ap.add_argument('--name', default='')
    ap.add_argument('--start', type=int, default=0); ap.add_argument('--owner', default=''); ap.add_argument('--cityrev', type=float, default=0)
    ap.add_argument('--currency', default=''); ap.add_argument('--out', default='project.json')
    ap.add_argument('--h2', default='green', choices=['green', 'grey'], help='for hydrogen buses: how the hydrogen is made')
    ap.add_argument('--mylib', default=None, help='path of the My Library file (mylib.py)')
    ap.add_argument('--shared', default=None, help='the shared CLIMB Library saved from the connector (get_shared_library)')
    ap.add_argument('--hazard', default='', help='adaptation: flood, heat, drought, storm, sea level, landslide')
    ap.add_argument('--loss-event', type=float, default=0, help='adaptation: damage in one bad event, in the local currency')
    ap.add_argument('--every', type=float, default=0, help='adaptation: a bad event comes about once every N years')
    ap.add_argument('--cut', type=float, default=0, help='adaptation: share of the damage the project avoids (50 or 0.5)')
    ap.add_argument('--cut-assumed', action='store_true', help='the share avoided is a choice, not from a study')
    a = ap.parse_args()
    MYLIB = a.mylib
    SHARED = a.shared
    res, hits = suggest(a)
    if res is None:
        if not hits:
            print('No action matches. Try fewer words, or: python3 lookup.py sectors'); sys.exit(1)
        print('Several actions match; pick one and run again with its exact name:')
        for i, r in enumerate(hits, 1):
            print(f"{i}. {r['Climate action']} ({r['Sector']}, {r['Type']}, priced with {r['Priced with (Unit costs sheet)']})")
        sys.exit(2)
    res.pop('library_row')
    json.dump(res, open(a.out, 'w', encoding='utf-8'), indent=1)
    print(table(res))
    print(f"\nSaved: {a.out}. Change any value in its \"inputs\", then run climb_model.py {a.out}")
