#!/usr/bin/env python3
"""My Library: the user's own additions to the CLIMB Library, kept in one JSON file that grows with use.

Claude cannot retrain itself, so this file is how CLIMB learns: every factor, price or action the user confirms
(with its source) is saved here, and suggest.py and lookup.py use it before the built-in Library.

Where the file is (first that exists, else the first writable of these):
  --file PATH, the CLIMB_MY_LIBRARY environment variable, ./my_library.json, ~/.climb/my_library.json
In claude.ai the file lives in the chat's files: the user downloads it and attaches it to the next chat (or adds it
to a Claude Project). In Claude Code, ~/.climb/my_library.json stays on the computer and is used every time.

Use:
  python3 mylib.py list
  python3 mylib.py add --applies-to "Hydrogen Buses for Public Transport" --key uc --value 25000000 --currency INR \
      --unit "per bus" --source "Supplier quote, Dec 2026"
  python3 mylib.py add --applies-to "Electric bus (12 m)" --key fuelL_per_unit --value 12000 --unit "litres a bus a year" --source "City depot logs 2025-26"
  python3 mylib.py add --applies-to "India" --key fuelP --value 95.2 --currency INR --unit "per litre" --source "Delhi pump price, 16 Dec 2026"
  python3 mylib.py add-action --sector Transport --name "Hydrogen bus refuelling station" --type Mitigation --life 20 \
      --upkeep 0.03 --unit station --priced-with "Other works (lump sum)" --income "Fuel sales"
  python3 mylib.py remove 3
  python3 mylib.py save-project project.json      save every value of the project that the user typed or Claude
                                                  researched (source starts with "you" or "Research"), and a new action
  python3 mylib.py save-city city.json            keep a city's profile (Your city form) for next time
  python3 mylib.py city Pune --out city.json      get it back

"applies-to" is a Library action, a priced item (Unit costs) or a country. Keys are project inputs (see references/inputs.md);
keys ending in _per_unit are multiplied by the project size (fuelL_per_unit, kwhtyped_per_unit, kwhu_per_unit,
goth_per_unit, ooth_per_unit, h2kg_per_unit). Money values with a currency are converted at Library rates.
"""
import argparse, datetime, json, os, sys

KEYS_NOTE = 'expv, prob, red (adaptation, with --city), uc, life, mnt, tariff, pvy, fuel, fuelP, efd, ef, kwhtyped, kwhu, ooth, goth, h2ef, h2price, or any key with _per_unit'


def candidates(path=None):
    c = []
    if path:
        c.append(path)
    if os.environ.get('CLIMB_MY_LIBRARY'):
        c.append(os.environ['CLIMB_MY_LIBRARY'])
    c += [os.path.join(os.getcwd(), 'my_library.json'), os.path.join(os.path.expanduser('~'), '.climb', 'my_library.json')]
    return c


def find(path=None):
    for p in candidates(path):
        if os.path.isfile(p):
            return p
    return None


def load(path=None):
    p = find(path)
    if not p:
        return {'about': 'CLIMB My Library: your own factors, prices and actions, each with its source.', 'entries': [], 'actions': []}, None
    with open(p, encoding='utf-8') as f:
        d = json.load(f)
    d.setdefault('entries', []); d.setdefault('actions', [])
    return d, p


def save(d, path=None):
    p = path or find(path) or os.path.join(os.getcwd(), 'my_library.json')
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
    return p


def entries_for(action, item, country, path=None, city=''):
    """Entries that apply to this project, most specific last (country, then item, then action; an entry saved for
    this city comes after the same entry without a city). An entry saved for another city is left out."""
    d, _ = load(path)
    city = (city or '').strip().lower()
    order = {country.lower(): 0, item.lower(): 1, action.lower(): 3}
    def level(e):
        t = str(e.get('applies_to', '')).lower().strip()
        if not t:
            return None
        if t in order:
            return order[t]
        # part of an action or item name, such as "hydrogen bus" for "Hydrogen Buses for Public Transport"
        words = [w.rstrip('s') for w in t.split()]
        name = (action + ' ' + item).lower()
        if len(t) >= 4 and all(w in name for w in words):
            return 2
        return None
    def lvl(e):
        c = str(e.get('city', '') or '').strip().lower()
        if c and c != city:
            return None
        lv = level(e)
        return None if lv is None else lv + (0.5 if c else 0)
    hits = [(lvl(e), i, e) for i, e in enumerate(d['entries'])]
    return [e for lv, i, e in sorted((h for h in hits if h[0] is not None), key=lambda h: (h[0], h[1]))]


# What a project's researched or typed values are saved against (see save_project).
COUNTRY_KEYS = {'ef', 'efd', 'ch4f', 'n2of', 'fuelP', 'tax', 'oncost'}
COUNTRY_CITY_KEYS = {'tariff', 'pvy', 'sal'}           # differ between cities or states
ACTION_KEYS = {'uc', 'life', 'mnt', 'des', 'cont', 'reu', 'rp'}
PER_UNIT_KEYS = {'kwhtyped', 'kwhu', 'fuelL', 'goth', 'ooth', 'h2kg', 'soth', 'rq', 'roth', 'woth', 'comps', 'repl', 'jobs', 'staff', 'out'}
ACTION_CITY_KEYS = {'expv', 'prob', 'red'}             # adaptation: the damage and how often it comes are local
MONEY_KEYS = {'uc', 'comps', 'repl', 'tariff', 'fuelP', 'soth', 'rp', 'roth', 'sal', 'ooth', 'expv', 'woth'}
SAVE_FROM = ('you', 'research', 'looked up', 'user', 'quote', 'tender', 'dpr', 'study')


def savable(src):
    s = str(src or '').strip().lower()
    return bool(s) and s.startswith(SAVE_FROM)


def builtin_actions():
    import csv
    lib = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'references', 'library', 'actions.csv')
    with open(lib, newline='', encoding='utf-8') as f:
        return {r['Climate action'].strip().lower() for r in csv.DictReader(f)}


def save_project(pj, src, d, today, dry=False):
    """Save every value of one project that the user typed or Claude researched (its source starts with "you",
    "Research" and so on), so the next project with the same action, country or city starts from it.
    Returns the lines saved."""
    out = []
    action, country, city = str(pj.get('action', '') or ''), str(pj.get('country', '') or ''), str(pj.get('city', '') or '')
    cur = str(pj.get('currency', '') or '')
    if not cur and country:
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import climb_model as cm
            cur = cm.country_values(country).get('Currency', '') or ''
        except Exception:
            cur = ''
    size = pj.get('size') or 0
    try:
        size = float(size)
    except (TypeError, ValueError):
        size = 0
    label = (pj.get('name') or action) + (f', {city}' if city else '')
    # a new action that is not in the built-in Library or My Library yet
    if action and action.strip().lower() not in builtin_actions() and not any(r['Climate action'].lower() == action.lower() for r in d['actions']):
        row = {'Type': 'Adaptation' if pj.get('adaptation') else 'Mitigation', 'Sector': pj.get('sector') or 'Other', 'Climate action': action,
               'Kind of action': 'Capital investment', 'Life (years)': str(pj.get('life') or 20), 'Upkeep (% of capital cost a year)': str(pj.get('mnt') if pj.get('mnt') is not None else 0.02),
               'Unit of size': pj.get('unit') or 'lump sum', 'Priced with (Unit costs sheet)': 'Other works (lump sum)', 'Income it can earn': 'None (public good)',
               'Wider benefits': '', 'Source': src.get('action') or f'Added with the project {label}', 'Added': today, 'My Library': 'yes'}
        d['actions'].append(row)
        out.append(f"New action: {action} ({row['Sector']}, {row['Type']})")
    for k, v in pj.items():
        s = src.get(k)
        if not savable(s) or not isinstance(v, (int, float)) or isinstance(v, bool):
            continue
        key, applies, ecity = k, None, ''
        if k in COUNTRY_KEYS and country:
            applies = country
        elif k in COUNTRY_CITY_KEYS and country:
            applies, ecity = country, city
        elif k in ACTION_KEYS and action:
            applies = action
        elif k in PER_UNIT_KEYS and action:
            if size > 0:
                key, v, applies = k + '_per_unit', round(v / size, 6), action
            else:
                applies = action
        elif k in ACTION_CITY_KEYS and action:
            applies, ecity = action, city
        if not applies or (v == 0 and k not in ('tax',)):
            continue
        e = {'applies_to': applies, 'key': key, 'value': v, 'currency': cur if k in MONEY_KEYS else '', 'unit': '',
             'source': str(s), 'note': f'from the project {label}', 'date': today}
        if ecity:
            e['city'] = ecity
        d['entries'] = [x for x in d['entries'] if not (x['applies_to'].lower() == applies.lower() and x['key'] == key
                                                        and str(x.get('city', '') or '').lower() == ecity.lower())]
        d['entries'].append(e)
        out.append(f"{applies}{' (' + ecity + ')' if ecity else ''} | {key} = {v:,g} {e['currency']} | {s}")
    return out


def main():
    ap = argparse.ArgumentParser(description='CLIMB My Library')
    ap.add_argument('cmd', choices=['list', 'add', 'add-action', 'remove', 'where', 'save-project', 'save-city', 'city'])
    ap.add_argument('n', nargs='?')
    ap.add_argument('--city', default=''); ap.add_argument('--country', default=''); ap.add_argument('--out')
    ap.add_argument('--file'); ap.add_argument('--applies-to'); ap.add_argument('--key'); ap.add_argument('--value')
    ap.add_argument('--currency', default=''); ap.add_argument('--unit', default=''); ap.add_argument('--source', default='')
    ap.add_argument('--note', default='')
    ap.add_argument('--sector'); ap.add_argument('--name'); ap.add_argument('--type', default='Mitigation'); ap.add_argument('--life', type=float, default=20)
    ap.add_argument('--upkeep', type=float, default=0.02); ap.add_argument('--priced-with', default='Other works (lump sum)'); ap.add_argument('--income', default='')
    ap.add_argument('--benefits', default='')
    a = ap.parse_args()
    d, p = load(a.file)
    today = datetime.date.today().isoformat()
    if a.cmd == 'where':
        print(p or f'No My Library file yet; it will be made at {a.file or os.path.join(os.getcwd(), "my_library.json")}')
        return
    if a.cmd == 'list':
        if not d['entries'] and not d['actions'] and not d.get('cities'):
            print('My Library is empty.' + (f' ({p})' if p else ''))
            return
        print(f'My Library: {p}')
        for i, e in enumerate(d['entries'], 1):
            print(f"{i}. {e['applies_to']}{' (' + e['city'] + ')' if e.get('city') else ''} | {e['key']} = {e['value']} {e.get('currency', '')} {e.get('unit', '')} | {e.get('source', '')} ({e.get('date', '')})")
        for c, v in d.get('cities', {}).items():
            print(f"City profile: {c} ({len(v.get('profile', {}))} values, saved {v.get('date', '')})")
        for r in d['actions']:
            print(f"Action: {r['Climate action']} ({r['Sector']}, {r['Type']}, life {r['Life (years)']}, priced with {r['Priced with (Unit costs sheet)']}) | {r.get('Source', '')}")
        return
    if a.cmd == 'remove':
        if not a.n or not a.n.isdigit() or int(a.n) > len(d['entries']):
            sys.exit('Give the number shown by: mylib.py list')
        e = d['entries'].pop(int(a.n) - 1)
        save(d, a.file or p)
        print(f"Removed: {e['applies_to']} | {e['key']}")
        return
    if a.cmd == 'add':
        if not (a.applies_to and a.key and a.value is not None):
            sys.exit('add needs --applies-to, --key and --value (keys: ' + KEYS_NOTE + ')')
        if not a.source:
            sys.exit('add needs --source: where the value comes from (a study, a quote, bills, a website and its date)')
        try:
            v = float(a.value)
        except ValueError:
            v = a.value
        e = {'applies_to': a.applies_to, 'key': a.key, 'value': v, 'currency': a.currency, 'unit': a.unit,
             'source': a.source, 'note': a.note, 'date': today}
        if a.city:
            e['city'] = a.city
        d['entries'] = [x for x in d['entries'] if not (x['applies_to'].lower() == a.applies_to.lower() and x['key'] == a.key
                                                        and str(x.get('city', '') or '').lower() == a.city.lower())]
        d['entries'].append(e)
        out = save(d, a.file or p)
        print(f"Saved to My Library ({out}): {a.applies_to} | {a.key} = {v} {a.currency} {a.unit} | {a.source}")
        return
    if a.cmd == 'save-project':
        if not a.n or not os.path.isfile(a.n):
            sys.exit('Use: mylib.py save-project project.json  (the file made by suggest.py, with your changes)')
        pj = json.load(open(a.n, encoding='utf-8'))
        projects = pj['projects'] if isinstance(pj.get('projects'), list) else [pj]
        lines = []
        for q in projects:
            inp = q.get('inputs', q)
            lines += save_project(inp, q.get('sources', {}) or {}, d, today)
        if not lines:
            print('Nothing new to save: every value came from the built-in Library or CLIMB defaults.')
            return
        out = save(d, a.file or p)
        print(f'Saved to My Library ({out}):')
        for ln in lines:
            print('- ' + ln)
        return
    if a.cmd == 'save-city':
        if not a.n or not os.path.isfile(a.n):
            sys.exit('Use: mylib.py save-city city.json')
        c = json.load(open(a.n, encoding='utf-8'))
        prof, srcs = c.get('profile', c), c.get('sources', {})
        keep = {k: v for k, v in prof.items() if v not in (None, '') and (srcs.get(k) or k in ('city', 'country', 'name'))}
        name = str(prof.get('city') or prof.get('name') or '').strip()
        if not name:
            sys.exit('city.json has no city name')
        key = (name + (', ' + str(prof.get('country')) if prof.get('country') else '')).strip()
        cities = d.setdefault('cities', {})
        for old in [k for k in cities if k.lower().split(',')[0].strip() == name.lower()]:
            del cities[old]
        cities[key] = {'profile': keep, 'sources': {k: srcs[k] for k in keep if k in srcs}, 'date': today}
        out = save(d, a.file or p)
        print(f'Saved the city profile of {key} to My Library ({out}): {len(keep)} values with sources.')
        return
    if a.cmd == 'city':
        want = (a.n or a.city or '').strip().lower()
        hit = [(k, v) for k, v in d.get('cities', {}).items() if want and (k.lower() == want or k.lower().split(',')[0].strip() == want)]
        if not hit:
            print(f'No saved city profile for {a.n or a.city} in My Library.')
            return
        k, v = hit[-1]
        body = {'profile': v['profile'], 'sources': v['sources']}
        if a.out:
            json.dump(body, open(a.out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
            print(f'City profile of {k} (saved {v.get("date", "")}) written to {a.out}.')
        else:
            print(json.dumps(body, indent=1, ensure_ascii=False))
        return
    if a.cmd == 'add-action':
        if not (a.sector and a.name and a.source):
            sys.exit('add-action needs --sector, --name and --source')
        row = {'Type': a.type, 'Sector': a.sector, 'Climate action': a.name, 'Kind of action': 'Capital investment', 'Life (years)': str(a.life),
               'Upkeep (% of capital cost a year)': str(a.upkeep), 'Unit of size': a.unit or 'lump sum', 'Priced with (Unit costs sheet)': a.priced_with,
               'Income it can earn': a.income or 'None (public good)', 'Wider benefits': a.benefits, 'Source': a.source, 'Added': today, 'My Library': 'yes'}
        d['actions'] = [r for r in d['actions'] if r['Climate action'].lower() != a.name.lower()] + [row]
        out = save(d, a.file or p)
        print(f"Saved new action to My Library ({out}): {a.name} ({a.sector})")


if __name__ == '__main__':
    main()
