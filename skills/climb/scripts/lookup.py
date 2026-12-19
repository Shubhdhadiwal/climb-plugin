#!/usr/bin/env python3
"""Search the CLIMB Library copied from the CLIMB offline Excel workbook (16 December 2026 Library).

Use:
  python3 lookup.py sectors                      # the Library's sectors, numbered, for a menu
  python3 lookup.py menu Energy                  # a short menu of actions in a sector (one per priced item, priced ones first)
  python3 lookup.py actions solar water          # climate actions: type, sector, life, upkeep, unit
  python3 lookup.py costs solar                  # unit costs with low, high, mid price, currency and source
  python3 lookup.py finance green loan           # funding instruments with typical rate and tenor
  python3 lookup.py grid india                   # grid emission factor and exchange rate for a country
  python3 lookup.py convert 45000 INR KES        # convert a Library price at the Library exchange rates (via USD)
Words are matched anywhere in a row, all words must appear, case does not matter.
"""
import csv, os, sys

LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'references', 'library')
FILES = {'actions': 'actions.csv', 'costs': 'unit_costs.csv', 'finance': 'finance.csv', 'grid': 'grid_and_fx.csv'}


def my_actions():
    """Actions the user added to My Library (mylib.py), marked as such."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import mylib
        return mylib.load()[0].get('actions', [])
    except Exception:
        return []


def action_rows():
    with open(os.path.join(LIB, FILES['actions']), newline='', encoding='utf-8') as f:
        return my_actions() + list(csv.DictReader(f))


def search(kind, words, limit=25):
    if kind == 'actions':
        rows = action_rows()
    else:
        with open(os.path.join(LIB, FILES[kind]), newline='', encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
    words = [w.lower() for w in words]
    hits = [r for r in rows if all(w in ' '.join(str(v) for v in r.values()).lower() for w in words)]
    if kind == 'grid' and words:
        exact = [r for r in hits if r['Country'].lower() == ' '.join(words)]
        hits = exact or hits
    return hits[:limit], len(hits)


def rate(cur):
    with open(os.path.join(LIB, FILES['grid']), newline='', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['Currency'].strip().upper() == cur.upper() and r['Currency per USD']:
                return float(r['Currency per USD']), r['Country']
    if cur.upper() == 'USD':
        return 1.0, 'United States'
    return None, None


def convert(amount, frm, to):
    a, _ = rate(frm); b, _ = rate(to)
    if a is None or b is None:
        return None
    return amount / a * b, a, b


def sectors():
    rows = action_rows()
    from collections import Counter
    return Counter(r['Sector'] for r in rows).most_common()


def menu(sector, limit=10):
    """Short list of actions in a sector: capital projects first, one per Library unit cost item, priced items first."""
    rows = [r for r in action_rows() if r['Sector'].lower() == sector.lower()]
    with open(os.path.join(LIB, FILES['costs']), newline='', encoding='utf-8') as f:
        price = {r['Item']: r['Price CLIMB uses (middle of the range)'] for r in csv.DictReader(f)}
    seen, out = set(), []
    def key(r):
        cap = r['Kind of action'].startswith('Capital')
        return (not r.get('My Library'), not cap, not price.get(r['Priced with (Unit costs sheet)']), len(r['Climate action']))
    for r in sorted(rows, key=key):
        it = r['Priced with (Unit costs sheet)']
        if it in seen and not r.get('My Library'):
            continue
        seen.add(it); out.append(r)
        if len(out) >= limit:
            break
    return out, len(rows)


if __name__ == '__main__':
    if len(sys.argv) >= 2 and sys.argv[1] == 'sectors':
        for i, (s_, n) in enumerate(sectors(), 1):
            print(f"{i}. {s_} ({n} actions)")
        sys.exit(0)
    if len(sys.argv) >= 3 and sys.argv[1] == 'menu':
        out, n = menu(' '.join(sys.argv[2:]))
        if not out:
            print('No such sector. Run: python3 lookup.py sectors'); sys.exit(1)
        for i, r in enumerate(out, 1):
            print(f"{i}. {r['Climate action']}{' (My Library)' if r.get('My Library') else ''} | {r['Type']} | priced with: {r['Priced with (Unit costs sheet)']} ({r['Unit of size']}) | "
                  f"life {r['Life (years)']} years | income: {r['Income it can earn']}")
        print(f"\n{n} actions in this sector in the Library; to find others: python3 lookup.py actions <words>")
        sys.exit(0)
    if len(sys.argv) == 5 and sys.argv[1] == 'convert':
        r = convert(float(sys.argv[2].replace(',', '')), sys.argv[3], sys.argv[4])
        if r is None:
            print('Currency not in the Library. Ask the user for an exchange rate.'); sys.exit(1)
        v, a, b = r
        print(f"{float(sys.argv[2].replace(',', '')):,.2f} {sys.argv[3].upper()} = {v:,.2f} {sys.argv[4].upper()} "
              f"(Library rates: {a:g} {sys.argv[3].upper()} and {b:g} {sys.argv[4].upper()} per USD, CLIMB Library 16 Dec 2026)")
        sys.exit(0)
    if len(sys.argv) < 2 or sys.argv[1] not in FILES:
        print(__doc__); sys.exit(1)
    hits, n = search(sys.argv[1], sys.argv[2:])
    for r in hits:
        print(' | '.join(f"{k}: {v}" for k, v in r.items() if v not in ('', None) and (sys.argv[1] != 'finance' or k != 'What it is')))
        if sys.argv[1] == 'finance':
            print('   What it is: ' + (r.get('What it is') or '')[:300])
    print(f"\n{n} match(es){', first 25 shown' if n > 25 else ''}.")
