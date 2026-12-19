#!/usr/bin/env python3
"""Make the CLIMB workspace: the full CLIMB tool (Your city, Projects in six steps, Results, Funding options,
Dashboard, Library, Guidebook, Concept note and PDF or Excel export) as one HTML file, already filled in.

Use:
  python3 climb_workspace.py project.json --out CLIMB_workspace.html
  python3 climb_workspace.py city_and_projects.json --out CLIMB_workspace.html

The JSON can be one project (the same keys as climb_model.py, see references/inputs.md), or
{"city": {...Your city fields...}, "projects": [ {...}, {...} ]}. City fields are listed in references/inputs.md.
Optional per project: "build_months" (months to build; goes into the concept note's duration row), "cn" (concept note fields typed by the user, such as summary, background, objective),
"tool" (fields in the tool's own format, copied as they are).

The file works offline in any browser (Excel and PDF export need an internet connection for their libraries).
Entries the user changes in the page are saved in that browser, separately for each workspace file.
"""
import json, os, sys, hashlib, csv

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import climb_model as cm

# climb_model key -> CLIMB tool "est" key (project steps 2 to 5)
EST = {'size': 'qsize', 'uc': 'quc', 'des': 'des', 'cont': 'cont', 'tax': 'tax', 'coth': 'c_oth', 'repl': 'repl', 'replyr': 'repl_yr',
       'tariff': 'tariff', 'fuelL': 'l_s', 'fuelP': 'diesel_price', 'soth': 's_oth', 'rq': 'rq1', 'rp': 'rp1', 'roth': 'r_oth',
       'mnt': 'mnt', 'staff': 'staff_n', 'sal': 'sal', 'oncost': 'oncost', 'kwhu': 'kwh_u', 'ooth': 'o_oth',
       'reu': 're_u', 'efd': 'ef_d', 'goth': 'g_oth', 'expv': 'exp_val', 'dmg': 'dmg', 'prob': 'prob', 'red': 'red', 'woth': 'wid_oth',
       'out': 'out', 'unit': 'unit', 'jobs': 'jobs_c', 'pvy': 'pvy'}
# climb_model key -> tool "a" (assumptions) key
ASSUME = {'dr': 'dr', 'edr': 'edr', 'gR': 'gR', 'gC': 'gC', 'mindscr': 'mindscr', 'life': 'life', 'pyear': 'pyear'}
CITY = [r['key'] for r in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'references', 'city_form.json'), encoding='utf-8'))
        if 'key' in r] + ['gpcby']
PRIVATE = {'Yes': 'Yes', 'Maybe': 'Maybe', 'No': 'No'}


def priced_with(action):
    f = os.path.join(HERE, '..', 'references', 'library', 'actions.csv')
    with open(f, newline='', encoding='utf-8') as fh:
        for r in csv.DictReader(fh):
            if r['Climate action'].strip().lower() == str(action).strip().lower():
                return r['Priced with (Unit costs sheet)']
    return ''


def to_tool(pj):
    """One climb_model project -> one CLIMB tool project."""
    given = set(pj)
    est, a = {}, {}
    for k, tk in EST.items():
        if k in given and pj[k] not in (None, ''):
            est[tk] = pj[k]
    # solar output: the tool works out kWh from the size when the action is priced as installed solar PV
    kwh = 0
    if cm.num(pj.get('kwhtyped')) > 0:
        kwh = cm.num(pj['kwhtyped'])
    elif cm.num(pj.get('pvkwp')) > 0:
        kwh = cm.num(pj['pvkwp']) * cm.num(pj.get('pvy'), 1400)
    item = priced_with(pj.get('action', ''))
    auto = kwh > 0 and item == 'Solar PV, installed' and abs(cm.num(pj.get('pvkwp')) - cm.num(pj.get('size'))) < 1e-9 \
        and cm.num(pj.get('kwhtyped')) <= 0
    if auto:
        est['pvy'] = cm.num(pj.get('pvy'), 1400)   # the tool works it out as size x output per kWp
    elif kwh > 0 or item in ('Solar PV, installed', 'Wind power, installed'):
        est['kwh_s'] = kwh                         # typed, so the tool does not work out its own figure
        est.pop('pvy', None)
    if 'ef' in given and pj['ef'] not in (None, ''):
        est['ef_p'] = pj['ef']           # the project's own grid factor; otherwise the country's factor is used
    if pj.get('fuel') in cm.FUELS:
        est['fuel'] = pj['fuel']
    if cm.num(pj.get('comps')) > 0:     # an extra lump sum that design, contingency and taxes apply to
        est['comps'] = [{'n': 'Other works (lump sum)', 'u': 'lump sum', 'q': '1', 'c': str(pj['comps'])}]
    for k, tk in ASSUME.items():
        if k in given and pj[k] not in (None, ''):
            a[tk] = pj[k]
    if 'cvalusd' in given:
        fx = cm.num(pj.get('fx'), 0) or None
        if fx:
            a['cval'] = round(cm.num(pj['cvalusd']) * fx)
    if pj.get('cityrev') not in (None, ''):
        a['cityrev'] = pj['cityrev']
    opts = pj.get('options') or cm.DEFAULTS['options']
    sc = []
    for o in opts[:3]:
        sc.append({'name': o.get('name', ''), 'g': cm.num(o.get('g')), 'l': cm.num(o.get('l')),
                   'instr': o.get('instr') or ('None (not used)' if not cm.num(o.get('l')) else ''),
                   'r': cm.num(o.get('r')), 't': int(round(cm.num(o.get('t'), 10)))})
    crit = cm.CRITERIA
    sco = pj.get('scores') or {}
    scores = [None] * 9
    # the tool keeps the scores in slots 0-3 and 5-8 (slot 4 is no longer used)
    slot = dict(zip(crit, [0, 1, 2, 3, 5, 6, 7, 8]))
    for c in crit:
        if c != 'Financial viability' and sco.get(c) not in (None, ''):
            scores[slot[c]] = sco[c]
    t = {'title': pj.get('name') or 'New project', 'sector': pj.get('sector', ''), 'action': pj.get('action', ''), 'mode': 'build',
         'est': est, 'a': a, 'd': {}, 'poor': cm.num(pj.get('poor')), 'wbv': {}, 'stage': pj.get('stage') or '1 Idea', 'scores': scores, 'sc': sc,
         'owner': pj.get('owner', ''), 'next': pj.get('next', '')}
    if pj.get('start') not in (None, ''):
        t['start'] = str(int(cm.num(pj['start'])))
    if pj.get('private_partner') in PRIVATE:
        t['pfit'] = PRIVATE[pj['private_partner']]
    if pj.get('location'):
        t['ploc'] = pj['location']
    if pj.get('cn'):
        t['cn'] = dict(pj['cn'])
    bm = cm.num(pj.get('build_months'))
    if bm > 0 and not (t.get('cn') or {}).get('dur') and t.get('start'):
        st, life = int(t['start']), int(cm.num(pj.get('life')) or 0)
        line = f"{int(bm)} months to build, in {st}"
        if life:
            line += f"; then it operates for {life} years ({st + 1} to {st + life}). The {life} years is how long the asset keeps working, not the build time"
        t.setdefault('cn', {})['dur'] = line
    if pj.get('tool'):
        for k, v in pj['tool'].items():
            if isinstance(v, dict) and isinstance(t.get(k), dict):
                t[k].update(v)
            else:
                t[k] = v
    return t


def seed(data):
    if 'projects' in data:
        city, projects = dict(data.get('city') or {}), data['projects']
    else:
        proj = data.get('inputs', data)
        city, projects = {}, [proj]
    for pj in projects:   # city fields given only in a project
        for k in ('city', 'country'):
            if pj.get(k) and not city.get(k):
                city[k] = pj[k]
        if pj.get('cityrev') not in (None, '') and not city.get('rev'):
            city['rev'] = pj['cityrev']
    profile = {k: city[k] for k in CITY if city.get(k) not in (None, '')}
    settings = {}
    cur = city.get('currency') or next((p.get('currency') for p in projects if p.get('currency')), '')
    if not cur and profile.get('country'):
        lib = cm.country_values(profile['country'])
        cur = lib['Currency'] if lib else ''
    if cur:
        settings['cur'] = cur
    # a project's own exchange rate (if typed) goes in the Library settings
    for pj in projects:
        if 'fx' in pj and cur:
            settings.setdefault('fx', {})[cur] = pj['fx']
    tp = [to_tool(p) for p in projects]
    key = hashlib.sha1(json.dumps([profile, tp], sort_keys=True, default=str).encode()).hexdigest()[:10]
    return {'key': key, 'profile': profile, 'settings': settings, 'projects': tp, 'open': 'projects'}


def tool_page():
    """The CLIMB tool page. It is one file (assets/climb_tool.html) or, in the directory
    copy, plain text parts under 256 KB each (assets/climb_tool/part-01.html, ...), joined in order."""
    one = os.path.join(HERE, '..', 'assets', 'climb_tool.html')
    if os.path.exists(one):
        return open(one, encoding='utf-8').read()
    d = os.path.join(HERE, '..', 'assets', 'climb_tool')
    parts = sorted(f for f in os.listdir(d) if f.startswith('part-') and f.endswith('.html'))
    return ''.join(open(os.path.join(d, f), encoding='utf-8').read() for f in parts)


def write(data, path):
    s = seed(data)
    tpl = tool_page()
    js = '<script>window.CLIMB_SEED=' + json.dumps(s, default=str).replace('</', '<\\/') + ';</script>'
    assert '<!--CLIMB_SEED-->' in tpl
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(tpl.replace('<!--CLIMB_SEED-->', js, 1))
    return s


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0].startswith('--'):
        print(__doc__); sys.exit(1)
    data = json.load(open(a[0], encoding='utf-8'))
    if '--city' in a:   # a Your city file from city_profile.py
        cj = json.load(open(a[a.index('--city') + 1], encoding='utf-8'))
        if 'projects' not in data:
            data = {'projects': [data.get('inputs', data)]}
        data['city'] = dict(cj.get('profile', cj), **(data.get('city') or {}))
    out = a[a.index('--out') + 1] if '--out' in a else 'CLIMB_workspace.html'
    s = write(data, out)
    print(f"CLIMB workspace saved: {out} ({len(s['projects'])} project(s), city: {s['profile'].get('city') or 'not set'}, "
          f"country: {s['profile'].get('country') or 'not set'}). Open it in a browser; every tab of CLIMB is there and filled in.")
