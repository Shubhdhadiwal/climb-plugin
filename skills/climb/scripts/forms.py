#!/usr/bin/env python3
"""CLIMB forms: the steps of CLIMB as small fill-in forms that Claude shows in the chat.

Each command prints one HTML fragment. Show it with the inline visual tool (show_widget) where you have it; otherwise
publish it as an HTML artifact. Values come filled in from the CLIMB Library; the user changes what they know, presses
a "?" to ask Claude about any field, and presses the main button to send the form back as their next message.
In the inline visual tool the buttons send the message themselves (sendPrompt); in an artifact they copy it, and the
user pastes it into the chat.

  python3 forms.py start   [--city Pune --country India]          step 1: what to do, sector, city and country
  python3 forms.py actions --sector Energy [--words solar]       step 2: pick the action, its size and start year
  python3 forms.py inputs  project.json                          step 3: check and change the suggested values
  python3 forms.py scores  project.json [--propose scores.json]  step 4: the seven screening scores
  python3 forms.py city    city.json [--section "Climate"]       the Your city form
  python3 forms.py results project.json                          the results, with next steps

Messages sent back start with "CLIMB form" so Claude can tell them apart. Keys are the project inputs in inputs.md;
shares are sent as fractions (8% = 0.08).
"""
import argparse, csv, html, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import climb_model as cm  # noqa: E402

LIB = os.path.join(HERE, '..', 'references', 'library')
E = html.escape

CSS = '''<style>
.cf{font-family:var(--font-sans,system-ui,sans-serif);color:var(--text-primary,#17231c);padding:.5rem 0}
.cf h3{font-size:16px;font-weight:500;margin:1.2rem 0 .4rem}.cf .muted{color:var(--text-secondary,#5f5e5a);font-size:13px}
.cf .row{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) 30px;gap:8px;align-items:center;padding:6px 0;border-bottom:.5px solid var(--border,#d9d7cf)}
.cf .row label{font-size:14px}.cf .src{font-size:11px;color:var(--text-muted,#77756f);grid-column:1/3}
.cf input,.cf select{width:100%;box-sizing:border-box;font-size:14px}.cf .u{font-size:12px;color:var(--text-secondary,#5f5e5a)}
.cf .ask{border:.5px solid var(--border-strong,#b9b6ad);background:transparent;border-radius:var(--radius,8px);width:28px;height:28px;cursor:pointer;color:var(--text-secondary,#5f5e5a)}
.cf .need{background:var(--bg-warning,#fff8d6)}.cf .go{margin-top:1rem;display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.cf .go button{padding:8px 14px;border-radius:var(--radius,8px);border:.5px solid var(--border-strong,#b9b6ad);background:transparent;cursor:pointer;font-size:14px;color:inherit}
.cf .go .main{background:var(--fill-primary,#176b42);color:var(--on-primary,#fff);border:0}.cf .err{color:var(--text-danger,#b3261e);font-size:13px}
.cf .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px}.cf .card{text-align:left;padding:10px 12px;border-radius:12px;border:.5px solid var(--border-strong,#b9b6ad);background:transparent;cursor:pointer;font-size:13px;color:inherit}
.cf .card[aria-pressed=true]{border:2px solid var(--fill-accent,#2f6fdd);background:var(--bg-accent,#eaf1fd)}.cf .seg button{min-width:44px}
</style>'''

JS = '''<script>
function cfSend(t,el){if(typeof sendPrompt==='function'){sendPrompt(t);return}
var m=document.getElementById('cfmsg');if(navigator.clipboard){navigator.clipboard.writeText(t).then(function(){m.textContent='Copied. Paste it into the chat with Claude.'}).catch(function(){m.textContent=t})}else{m.textContent=t}}
document.querySelectorAll('.cf .ask').forEach(function(b){b.addEventListener('click',function(){if(b.dataset.q){cfSend(b.dataset.q);return}var r=b.closest('.row'),i=r.querySelector('input,select'),u=r.querySelector('.u'),s=r.querySelector('.src');
cfSend('CLIMB help: In the CLIMB form'+(window.cfName?' for '+cfName:'')+', what does "'+b.dataset.l+'" mean, how does it change the results, and where can I find a better figure? It now says '+(i&&i.value?i.value:'nothing')+(u?' '+u.textContent:'')+(s&&s.textContent?' ('+s.textContent+')':'')+'.')})});
function cfMark(b,on){b.setAttribute('aria-pressed',on?'true':'false');b.style.border=on?'2px solid var(--fill-accent,#2f6fdd)':'';b.style.background=on?'var(--bg-accent,#eaf1fd)':'';b.style.fontWeight=on?'500':''}
document.querySelectorAll('.cf .cards button[aria-pressed=true],.cf .seg button[aria-pressed=true]').forEach(function(b){cfMark(b,true)});
document.querySelectorAll('.cf .cards,.cf .seg').forEach(function(g){g.querySelectorAll('button').forEach(function(b){b.addEventListener('click',function(){g.querySelectorAll('button').forEach(function(x){cfMark(x,false)});cfMark(b,true);var e=document.getElementById('cferr');if(e)e.textContent='';if(window.cfPick)cfPick(g,b)})})});
function cfVal(i){var v=i.value.trim();if(i.dataset.k==='text'||i.tagName==='SELECT'&&isNaN(parseFloat(v)))return v;if(v==='')return null;var n=parseFloat(v.replace(/,/g,''));if(isNaN(n))return undefined;return i.dataset.k==='pct'?Math.round(n*1e4)/1e6:n}
function cfPicked(id){var b=document.querySelector('#'+id+' button[aria-pressed=true]');return b?b.dataset.v:''}
</script>'''


def wrap(title, body, script=''):
    return (f'<div class="cf"><h2 class="sr-only" style="position:absolute;left:-9999px">{E(title)}</h2>{body}'
            f'<div class="go" id="cfgo"></div><p class="err" id="cferr"></p><p class="muted" id="cfmsg"></p></div>'
            + CSS + JS + (f'<script>{script}</script>' if script else ''))


def ask_btn(q='', label=''):
    attr = f'data-q="{E(q, quote=True)}"' if q else f'data-l="{E(label, quote=True)}"'
    return f'<button type="button" class="ask" aria-label="Ask Claude" title="Ask Claude about this" {attr}>?</button>'


def short(src, n=90):
    src = str(src or '')
    return src if len(src) <= n else src[:n].rsplit(' ', 1)[0] + '...'


def rows(name):
    with open(os.path.join(LIB, name), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def go_buttons(main_label, main_js, extra=()):
    """Buttons go in after the form has streamed in, so a half-drawn form cannot be sent."""
    btns = [f'<button type="button" class="main" onclick="{E(main_js, quote=True)}">{E(main_label)} &#8599;</button>']
    for label, q in extra:
        btns.append(f'<button type="button" onclick="cfSend({E(json.dumps(q), quote=True)})">{E(label)} &#8599;</button>')
    return "document.getElementById('cfgo').innerHTML=" + json.dumps(''.join(btns)) + ';'


# ---------- step 1 ----------
def form_start(a):
    sectors = []
    for r in rows('actions.csv'):
        if r['Sector'] not in sectors:
            sectors.append(r['Sector'])
    what = [('new', 'Screen a new project', 'Pick an action from the Library'), ('several', 'Compare several projects', 'Rank them on one dashboard'),
            ('report', 'Use figures from a report', 'A DPR, feasibility study or budget'), ('ask', 'Ask how CLIMB works', 'The Library, methods and Disha')]
    body = '<h3>What would you like to do?</h3><div class="cards" id="what">' + ''.join(
        f'<button type="button" class="card" data-v="{E(v)}" aria-pressed="{"true" if v == "new" else "false"}"><b>{E(t)}</b><br><span class="muted">{E(s)}</span></button>'
        for v, t, s in what) + '</div>'
    body += '<h3>Which sector is the project in?</h3><div class="cards" id="sector">' + ''.join(
        f'<button type="button" class="card" data-v="{E(s)}" aria-pressed="false">{E(s)}</button>' for s in sectors) + '</div>'
    body += ('<h3>Where is it?</h3><div class="row"><label for="city">City or town</label>'
             f'<input id="city" data-k="text" value="{E(a.city or "")}" placeholder="for example Pune"><span></span></div>'
             '<div class="row"><label for="country">Country</label>'
             f'<input id="country" data-k="text" value="{E(a.country or "")}" placeholder="for example India" ><span></span></div>')
    js = ('function cfGo(){var w=cfPicked("what"),s=cfPicked("sector"),c=document.getElementById("city").value.trim(),k=document.getElementById("country").value.trim(),e=document.getElementById("cferr");'
          'if(w==="new"&&!s){e.textContent="Pick a sector first, or ask Claude for help.";return}if(w!=="ask"&&!k){e.textContent="Type the country first. It sets the currency and the grid factor.";return}'
          'cfSend("CLIMB form start: "+w+(s?" · Sector: "+s:"")+(c?" · City: "+c:"")+(k?" · Country: "+k:""))}')
    js += go_buttons('Continue', 'cfGo()', [('Not sure which sector', 'CLIMB help: I am not sure which sector my project is in. Ask me what it does and suggest one.')])
    return wrap('CLIMB step 1: what to do, sector and place', body, js)


# ---------- step 2 ----------
def form_actions(a):
    import lookup
    if a.words:
        hits, _ = lookup.search('actions', a.words.split(), 200)
        pick = [r for r in hits if not a.sector or r['Sector'].lower() == a.sector.lower()][:a.limit]
        n = len(pick)
    else:
        pick, n = lookup.menu(a.sector or '', a.limit)
    acts = range(n)
    body = f'<h3>Which action? <span class="muted">({len(acts)} in {E(a.sector or "")} in the Library; these are the main ones)</span></h3><div class="cards" id="act">'
    for r in pick:
        body += (f'<button type="button" class="card" data-v="{E(r["Climate action"])}" data-unit="{E(r["Unit of size"])}" aria-pressed="false">'
                 f'<b>{E(r["Climate action"])}</b><br><span class="muted">{E(r["Type"])} · life {E(r["Life (years)"])} years · size in {E(r["Unit of size"])}</span></button>')
    body += '</div>'
    body += ('<div class="row"><label for="other">Not listed? Describe your project</label><input id="other" data-k="text" placeholder="for example cool roofs on schools"><span></span></div>'
             '<h3>How big, and when?</h3>'
             '<div class="row"><label for="size">Size <span class="u" id="unit">(pick an action)</span></label><input id="size" type="number" min="0" step="any"><span></span></div>'
             f'<div class="row"><label for="start">Start year</label><input id="start" type="number" min="2020" max="2060" step="1" value="{a.start}">'
             + ask_btn('CLIMB help: How does the start year change the results, and what is short, medium and long term in CLIMB?') + '</div>')
    js = ('window.cfPick=function(g,b){if(g.id==="act")document.getElementById("unit").textContent="("+b.dataset.unit+")"};'
          'function cfGo(){var v=cfPicked("act"),o=document.getElementById("other").value.trim(),s=document.getElementById("size").value,y=document.getElementById("start").value,e=document.getElementById("cferr");'
          'if(!v&&!o){e.textContent="Pick an action, or describe your project.";return}if(v&&!(parseFloat(s)>0)){e.textContent="Type the size first.";return}'
          'cfSend("CLIMB form action: "+(v||("not listed: "+o))+(s?" · Size: "+s:"")+" · Start year: "+y)}')
    js += go_buttons('Suggest the values', 'cfGo()', [('Show more actions', f'CLIMB help: show me more actions in {a.sector} from the Library.')])
    return wrap('CLIMB step 2: action, size and start year', body, js)


# ---------- step 3 ----------
GROUPS = [
    ('Building it', [('size', 'Size', 'num'), ('uc', 'Cost per unit', 'num'), ('des', 'Design and supervision', 'pct'), ('cont', 'Contingency', 'pct'),
                     ('tax', 'Taxes', 'pct'), ('build_months', 'Time to build (months)', 'num'), ('life', 'Life after it is built (years)', 'num')]),
    ('Running it', [('mnt', 'Upkeep a year (share of capital cost)', 'pct'), ('ooth', 'Other running cost a year', 'num'), ('kwhu', 'New electricity used a year (kWh)', 'num'),
                    ('staff', 'Extra staff', 'num'), ('sal', 'Monthly salary per person', 'num')]),
    ('What it saves or earns', [('pvkwp', 'Solar size (kWp)', 'num'), ('pvy', 'Solar output per kWp a year (kWh)', 'num'), ('kwhtyped', 'Electricity saved or made a year (kWh)', 'num'),
                                ('tariff', 'Electricity price per kWh', 'num'), ('fuelL', 'Fuel saved a year (litres)', 'num'), ('fuelP', 'Fuel price per litre', 'num'),
                                ('h2kg', 'Hydrogen used a year (kg)', 'num'), ('rq', 'Units sold a year', 'num'), ('rp', 'Price per unit sold', 'num'), ('roth', 'Other income a year', 'num'),
                                ('soth', 'Other savings a year', 'num'), ('woth', 'Other wider benefits a year', 'num')]),
    ('Losses it avoids (adaptation)', [('expv', 'Damage in one bad event', 'num'), ('prob', 'Chance of a bad event in a year', 'pct'), ('red', 'Share of the damage avoided', 'pct')]),
    ('Greenhouse gas', [('ef', 'Grid emission factor (tCO2e per MWh)', 'num'), ('goth', 'Other greenhouse gas change (tCO2e a year)', 'num')]),
    ('Timing and money', [('start', 'Start year', 'int'), ('dr', 'Discount rate', 'pct'), ('edr', 'Social discount rate', 'pct'), ('gR', 'Income and savings rise a year', 'pct'),
                          ('gC', 'Costs rise a year', 'pct'), ('cityrev', 'City revenue a year (optional)', 'num')]),
]
MONEY = {'uc', 'ooth', 'sal', 'tariff', 'fuelP', 'rp', 'roth', 'soth', 'woth', 'expv', 'cityrev'}


def load_project(path):
    d = json.load(open(path, encoding='utf-8'))
    if isinstance(d.get('projects'), list):
        d = d['projects'][0]
    return d.get('inputs', d), d.get('sources', {}) or {}, d.get('needed', []) or []


def form_inputs(a):
    P, SRC, NEED = load_project(a.file)
    out = cm.run(P)
    p, cur = out['inputs'], out['inputs'].get('currency') or ''
    unit = P.get('unit') or 'unit'
    adapt = bool(P.get('adaptation'))
    hide = {'ef', 'goth', 'kwhtyped', 'fuelL', 'fuelP', 'kwhu', 'pvkwp', 'pvy', 'h2kg'} if adapt else {'expv', 'prob', 'red'}
    name = P.get('name') or P.get('action') or 'the project'
    body = (f'<p class="muted">{E(name)} · {E(str(P.get("city", "")))}, {E(str(P.get("country", "")))} · values in {E(cur)}. '
            'Each value is filled in from the CLIMB Library or defaults; change any you know better. Press ? to ask Claude about a value.</p>')
    for title, fields in GROUPS:
        part = ''
        for k, label, kind in fields:
            if k in hide:
                continue
            show = k in SRC or k in ('size', 'uc', 'start', 'dr') or (adapt and k in ('expv', 'prob', 'red'))
            if not show:
                continue
            v = P.get(k, p.get(k))
            v = '' if v in (None, '') else v
            if kind == 'pct' and v != '':
                v = round(cm.num(v) * 100, 4)
                v = int(v) if v == int(v) else v
            elif isinstance(v, float):
                v = round(v, 4)
            if isinstance(v, float) and v == int(v):
                v = int(v)
            u = f'{cur} per {unit}' if k == 'uc' else (cur if k in MONEY else ('%' if kind == 'pct' else (unit if k == 'size' else '')))
            src = SRC.get(k, '')
            missing = v in ('', 0) and k in ('uc', 'expv', 'prob', 'red', 'kwhtyped', 'fuelL')
            part += (f'<div class="row{" need" if missing else ""}"><label for="f_{k}">{E(label)} <span class="u">{E(u)}</span></label>'
                     f'<input id="f_{k}" data-key="{k}" data-k="{kind}" type="number" step="any" value="{E(str(v))}" data-was="{E(str(v))}">{ask_btn(label=label)}'
                     f'<span class="src">{E(short(src))}</span></div>')
        if title.startswith('Losses') and adapt:
            part = ('<div class="row"><label for="f_hazard">Hazard</label><select id="f_hazard" data-key="hazard" data-k="text">'
                    + ''.join(f'<option{" selected" if h == P.get("hazard", "flood") else ""}>{h}</option>' for h in ('flood', 'heat', 'drought', 'storm', 'sea level', 'landslide'))
                    + '</select><span></span></div>' + part)
        if part:
            body += f'<h3>{E(title)}</h3>' + part
    opts = P.get('options') or []
    if opts:
        body += '<h3>Funding options to compare</h3>'
        for i, o in enumerate(opts[:3]):
            body += (f'<div class="row"><label>{"ABC"[i]}. {E(o.get("name", ""))}</label><span class="u">grant {cm.num(o.get("g")) * 100:g}%, loan {cm.num(o.get("l")) * 100:g}%'
                     + (f' at {cm.num(o.get("r")) * 100:g}% over {o.get("t")} years' if cm.num(o.get('l')) else '') + '</span>'
                     + ask_btn(f'CLIMB help: Explain funding option {"ABC"[i]} ({o.get("name", "")}) for {name}, and suggest a better one if there is.') + '</div>')
    if NEED:
        body += '<h3>Still needed</h3>' + ''.join(f'<p class="muted">{E(n)}</p>' for n in NEED)
    js = 'window.cfName=' + json.dumps(name) + ';' + ('function cfGo(){var ch={},bad=[];document.querySelectorAll(".cf [data-key]").forEach(function(i){var v=cfVal(i);'
          'if(v===undefined){bad.push(i.dataset.key);return}if(String(i.value)!==String(i.dataset.was===undefined?"":i.dataset.was))ch[i.dataset.key]=v});'
          'var e=document.getElementById("cferr");if(bad.length){e.textContent="Check these values: "+bad.join(", ");return}'
          'cfSend("CLIMB form inputs for '+ json.dumps(name)[1:-1].replace('"', '') + ': "+(Object.keys(ch).length?"changed "+JSON.stringify(ch):"no changes")+" · run CLIMB")}')
    js += go_buttons('Run CLIMB', 'cfGo()', [('Look up missing values', f'CLIMB help: Look up the values still missing or rough for {name} from official sources, with their sources, then show me the form again.')])
    return wrap('CLIMB step 3: check the suggested values', body, js)


# ---------- step 4 ----------
CRIT = [('Climate impact', 'How much it cuts greenhouse gas or climate harm.'), ('Climate risk reduction', 'How much it protects people and assets from floods, heat and drought.'),
        ('Scalability', 'Whether it can be repeated or grown.'), ('City Development Priority', 'How well it fits the city plan, budget or climate action plan.'),
        ('Political acceptability', 'Whether leaders and the public are likely to back it.'), ('Technology readiness', 'Whether the technology is proven and can be run locally.'),
        ('Funding secured', 'How much of the money is already lined up.')]


def form_scores(a):
    P, SRC, _ = load_project(a.file)
    have = P.get('scores') or {}
    prop = json.load(open(a.propose, encoding='utf-8')) if a.propose else {}
    name = P.get('name') or P.get('action') or 'the project'
    body = f'<p class="muted">Screening scores for {E(name)}: 1 low, 2 medium, 3 high. Financial viability is worked out from the results.</p>'
    for i, (c, d) in enumerate(CRIT):
        pc = prop.get(c)
        v = have.get(c) or (pc.get('score') if isinstance(pc, dict) else pc)
        why = pc.get('why', '') if isinstance(pc, dict) else ''
        body += (f'<div class="row"><label>{E(c)}<br><span class="muted">{E(why or d)}</span></label><span class="seg" id="s{i}" data-c="{E(c)}">'
                 + ''.join(f'<button type="button" class="card" data-v="{n}" aria-pressed="{"true" if str(v) == str(n) else "false"}">{n}</button>' for n in (1, 2, 3))
                 + '</span>' + ask_btn(f'CLIMB help: How should I score "{c}" (1 to 3) for {name}? {d}') + '</div>')
    js = ('function cfGo(){var s={},miss=[];document.querySelectorAll(".cf .seg").forEach(function(g){var b=g.querySelector("button[aria-pressed=true]");if(b)s[g.dataset.c]=+b.dataset.v;else miss.push(g.dataset.c)});'
          'var e=document.getElementById("cferr");if(miss.length){e.textContent="Score these too: "+miss.join(", ");return}'
          'cfSend("CLIMB form scores: "+JSON.stringify(s)+" · make the files")}')
    js += go_buttons('Save scores and make the files', 'cfGo()', [('Suggest scores for me', f'CLIMB help: Suggest the seven screening scores for {name} with a reason each, then show me the scores form again.')])
    return wrap('CLIMB step 4: screening scores', body, js)


# ---------- Your city ----------
def form_city(a):
    form = json.load(open(os.path.join(HERE, '..', 'references', 'city_form.json'), encoding='utf-8'))
    d = json.load(open(a.file, encoding='utf-8')) if a.file and os.path.isfile(a.file) else {}
    prof, srcs = d.get('profile', d), d.get('sources', {})
    body, sec, on = '<p class="muted">Your city: fill in what you know, or press ? and Claude looks it up with a source.</p>', '', True
    for r in form:
        if 'section' in r:
            sec = r['section']
            on = not a.section or a.section.lower() in sec.lower()
            if on:
                body += f'<h3>{E(sec)}</h3>'
            continue
        if not on:
            continue
        k, v = r['key'], prof.get(r['key'], '')
        kind = 'text' if r['type'] in ('text', 'country', 'select') else ('pct' if r['type'] == 'pct' else 'num')
        if kind == 'pct' and v not in ('', None):
            v = round(cm.num(v) * 100, 4)
        typ = 'text' if kind == 'text' else 'number" step="any'
        body += (f'<div class="row"><label for="c_{k}">{E(r["label"])} <span class="u">{E(r.get("unit") or ("%" if kind == "pct" else ""))}</span></label>'
                 f'<input id="c_{k}" data-key="{k}" data-k="{kind}" type="{typ}" value="{E(str(v))}" data-was="{E(str(v))}">{ask_btn(label=r["label"])}'
                 f'<span class="src">{E(short(srcs.get(k) or r.get("note") or ""))}</span></div>')
    js = 'window.cfName=' + json.dumps('the Your city form of ' + str(prof.get('city') or 'my city')) + ';' + ('function cfGo(){var ch={};document.querySelectorAll(".cf [data-key]").forEach(function(i){var v=cfVal(i);if(v!==undefined&&String(i.value)!==String(i.dataset.was))ch[i.dataset.key]=v});'
          'cfSend("CLIMB form city: "+(Object.keys(ch).length?"changed "+JSON.stringify(ch):"no changes"))}')
    js += go_buttons('Save the city form', 'cfGo()', [('Look up the empty ones', 'CLIMB help: Look up the empty fields of the Your city form from official sources, with sources, then show me the form again.')])
    return wrap('CLIMB: Your city', body, js)


# ---------- results ----------
def form_results(a):
    P, SRC, _ = load_project(a.file)
    out = cm.run(P)
    R, cur = out['results'], out['inputs'].get('currency') or ''
    adapt = bool(P.get('adaptation')) and not R.get('ghg')
    def card(label, val):
        return (f'<div style="background:var(--bg-neutral,#f1efe8);border-radius:var(--radius,8px);padding:12px">'
                f'<div class="muted">{E(label)}</div><div style="font-size:20px;font-weight:500">{E(val)}</div></div>')
    m = lambda v: f'{v / 1e6:,.1f} m' if abs(v) >= 1e6 else f'{v:,.0f}'
    irr = R.get('irr')
    cards = [card('Capital cost', f'{m(R["capex"])} {cur}'), card('Net present value', f'{m(R["npv"])} {cur}'),
             card('Financial IRR', f'{irr * 100:.1f}%' if isinstance(irr, (int, float)) else 'below 0%'),
             card('Grant to break even', f'{m(max(0, R.get("vgf", 0) or 0))} {cur}'),
             card('Avoided losses a year' if adapt else 'GHG cut a year', f'{m(R.get("wid", 0))} {cur}' if adapt else f'{R.get("ghg", 0):,.1f} tCO2e'),
             card('Economic NPV', f'{m(R.get("enpv", 0))} {cur}')]
    body = (f'<p class="muted">{E(P.get("name") or "")}: {E(R.get("reading", ""))}</p>'
            '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px">' + ''.join(cards) + '</div>')
    nm = P.get('name') or 'this project'
    js = go_buttons('Make the concept note and workspace', 'cfSend("CLIMB form next: scores, then the concept note and workspace for ' + nm.replace('"', '') + '")', [
        ('Compare funding options', f'CLIMB help: Compare the funding options for {nm} in plain words and say which suits the city.'),
        ('Change some values', f'CLIMB help: Show me the inputs form for {nm} again.'),
        ('What would make it work?', f'CLIMB help: What would make {nm} pay for itself or bankable? Try a few changes and show the effect.')])
    return wrap('CLIMB results', body, js)


def main():
    ap = argparse.ArgumentParser(description='CLIMB forms for the chat')
    ap.add_argument('step', choices=['start', 'actions', 'inputs', 'scores', 'city', 'results'])
    ap.add_argument('file', nargs='?')
    ap.add_argument('--city', default=''); ap.add_argument('--country', default=''); ap.add_argument('--sector', default='')
    ap.add_argument('--words', default=''); ap.add_argument('--limit', type=int, default=8)
    ap.add_argument('--start', type=int, default=__import__('datetime').date.today().year + 1)
    ap.add_argument('--propose'); ap.add_argument('--section', default='')
    ap.add_argument('--out')
    a = ap.parse_args()
    if a.step in ('inputs', 'scores', 'results') and not a.file:
        sys.exit(f'forms.py {a.step} needs the project file')
    h = {'start': form_start, 'actions': form_actions, 'inputs': form_inputs, 'scores': form_scores, 'city': form_city, 'results': form_results}[a.step](a)
    if a.out:
        open(a.out, 'w', encoding='utf-8').write(h)
        print(f'Saved {a.out} ({len(h):,} characters). Show it with show_widget (widget_code = the file\'s text), or as an HTML artifact.')
    else:
        print(h)


if __name__ == '__main__':
    main()
