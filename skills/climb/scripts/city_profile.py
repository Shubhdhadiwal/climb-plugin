#!/usr/bin/env python3
"""Show and fill the CLIMB "Your city" form (city profile, municipal finances,
services and climate data) - the same fields as the Your city tab of the tool.

  city_profile.py                         print the empty form as tables
  city_profile.py --file city.json        print the form with saved values
  city_profile.py --file city.json --set pop=7400000 --source pop="Census 2011" ...
                                          save values (and their sources), then print
  city_profile.py --json                  print the field list as JSON

city.json looks like {"profile": {"pop": 7400000, ...}, "sources": {"pop": "..."}}.
Pass it to climb_workspace.py with --city city.json so the Your city tab is filled.
Never make up a value: leave it blank, or label it Assumption in its source.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FORM = json.load(open(os.path.join(HERE, '..', 'references', 'city_form.json'), encoding='utf-8'))
NUM = ('num', 'cur', 'pct')


def load(path):
    if path and os.path.exists(path):
        d = json.load(open(path, encoding='utf-8'))
        if 'profile' not in d:
            d = {'profile': d, 'sources': {}}
        d.setdefault('sources', {})
        return d
    return {'profile': {}, 'sources': {}}


def unit(r, prof):
    if r['type'] == 'cur':
        try:
            sys.path.insert(0, HERE)
            import climb_model as cm
            return cm.country_values(prof['country'])['Currency']
        except Exception:
            return 'local currency'
    if r['type'] == 'pct':
        return '%'
    return r['unit']


def show(d):
    prof, src = d['profile'], d['sources']
    keys = {r['key'] for r in FORM if 'key' in r}
    filled = sum(1 for k in keys if prof.get(k) not in (None, ''))
    out = ['Your city form: %d of %d fields filled.' % (filled, len(keys)), '']
    for r in FORM:
        if 'section' in r:
            out += ['', '**%s**' % r['section'], '', '| Field | Value | Unit | Source or note |', '|---|---|---|---|']
            continue
        v = prof.get(r['key'], '')
        if r['type'] == 'pct' and v not in ('', None):
            v = '%g' % (float(v) * 100 if abs(float(v)) <= 1 else float(v))
        note = src.get(r['key']) or ('*' + r['note'] + '*' if r['note'] else '')
        out.append('| %s | %s | %s | %s |' % (r['label'], v if v not in (None, '') else '-', unit(r, prof), note.replace('|', '/')))
    out += ['', 'The GHG inventory by sector (GPC) is optional and is filled in on the Your city tab itself.']
    return '\n'.join(out)


def main(a):
    if '--json' in a:
        print(json.dumps(FORM, indent=1, ensure_ascii=False)); return
    path = a[a.index('--file') + 1] if '--file' in a else None
    d = load(path)
    types = {r['key']: r['type'] for r in FORM if 'key' in r}
    changed = False
    for flag, tgt in (('--set', 'profile'), ('--source', 'sources')):
        i = 0
        while flag in a[i:]:
            j = a.index(flag, i)
            k, _, v = a[j + 1].partition('=')
            if k not in types:
                sys.exit('Unknown field %r. Run city_profile.py --json for the list.' % k)
            if tgt == 'profile' and types[k] in NUM and v != '':
                v = float(v.replace(',', ''))
                if types[k] == 'pct' and abs(v) > 1:
                    v = v / 100
                v = int(v) if v == int(v) and types[k] != 'pct' else v
            d[tgt][k] = v
            changed = True
            i = j + 2
    if changed:
        path = path or 'city.json'
        json.dump(d, open(path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        print('Saved to %s\n' % path)
    print(show(d))


if __name__ == '__main__':
    main(sys.argv[1:])
