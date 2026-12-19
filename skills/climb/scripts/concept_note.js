#!/usr/bin/env node
/* Concept note in the CLIMB online tool's own template, written as a Word file (.doc) and as text.
   It runs the CLIMB tool's own engine and concept note code from the workspace file, so the wording and the
   figures are the ones the online tool gives.

   Use:
     node concept_note.js CLIMB_workspace.html --out concept_note.doc            # full concept note
     node concept_note.js CLIMB_workspace.html --kind pin --out pin.doc          # project information note
     node concept_note.js CLIMB_workspace.html --project 2 --out note2.doc       # second project in the workspace
   Make the workspace first: python3 climb_workspace.py project.json --out CLIMB_workspace.html
   Needs Node.js only (no packages). */
const fs = require('fs'), vm = require('vm');
const args = process.argv.slice(2);
if (!args[0] || args[0].startsWith('--')) { console.log('Use: node concept_note.js CLIMB_workspace.html [--kind cn|pin] [--project N] --out concept_note.doc'); process.exit(1); }
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const kind = opt('--kind', 'cn'), pn = parseInt(opt('--project', '1'), 10) - 1, outPath = opt('--out', kind === 'pin' ? 'project_information_note.doc' : 'concept_note.doc');
const html = fs.readFileSync(args[0], 'utf8');
const grab = (start, end) => { const i = html.indexOf(start); if (i < 0) return null; const j = html.indexOf(end, i + start.length); return html.slice(i + start.length, j); };
const data = JSON.parse(grab('window.CLIMB_DATA=', ';</script>').replace(/<\\\//g, '</'));
const seedTxt = grab('window.CLIMB_SEED=', ';</script>');
if (!seedTxt) { console.error('This HTML has no project in it. Make it with climb_workspace.py first.'); process.exit(1); }
const seed = JSON.parse(seedTxt.replace(/<\\\//g, '</'));
const si = html.indexOf('<script>\n{\nconst $=') + 8, se = html.indexOf('</script>', si);
let code = html.slice(si, se);
const bootIdx = code.lastIndexOf('/* ---------- boot ---------- */'), tail = code.slice(bootIdx), closeIdx = tail.lastIndexOf('}');
code = code.slice(0, bootIdx) + `
D=__data;D.fin.forEach(f=>FIN[f[1]]=f);D.uc.forEach(u=>{u[7]=has(u[4])||has(u[5])?'INR':/Example value/.test(u[6]||'')?'MYR':has(u[3])?'USD':''});B0={acts:D.acts.slice(),uc:D.uc.slice(),grid:D.grid.slice(),fx:Object.assign({},D.fx)};
S.profile=__seed.profile||{};S.settings=Object.assign(S.settings,__seed.settings||{});
S.projects=(__seed.projects||[]).map(p=>Object.assign({id:uid(),mode:'build',est:{},d:{},a:{},poor:0,wbv:{},stage:'1 Idea',scores:[]},p));
buildLib();
__out.go=(j,kind)=>{const p=S.projects[j];if(!p)return null;const m=model(p),o=m.o,I=m.I,J=jobs(p,m),B=bankab(p,m),a=ACT[p.action];
 return {title:p.title,place:[S.profile.city,S.profile.country].filter(Boolean).join(', '),cur:cur(),
  band:[p.sector,a?.[0],termOf(p)?termOf(p)+(I.start?' (starts '+I.start+')':''):'',p.stage?'Stage: '+String(p.stage).replace(/^\\d+\\s*/,''):''].filter(Boolean).join(' · '),
  facts:[['Capital cost',fM(I.capex)+' '+cur()],['Net present value',fM(o.npv)+' '+cur()],['Grant needed to break even',o.vgf>0?fM(o.vgf)+(o.vgfp!==null?' ('+fP(o.vgfp)+')':''):'None'],
   (I.ghg||!/Adaptation/.test(a?.[0]||'')?['GHG cut a year',I.ghg?f0(I.ghg)+' tCO₂e':'Not measured']:['Avoided losses a year',I.wid?fM(I.wid)+' '+cur():'To estimate']),['Financial IRR · payback',(o.irr===null?'below 0%':fP(o.irr))+' · '+(typeof o.payback==='number'?o.payback.toFixed(1)+' years':o.payback)],
   ['Jobs to build',J.build!==null?f0(J.build)+' job-years':'No built-in factor']],
  adapt:/Adaptation/.test(a?.[0]||'')&&!/Mitigation/.test(a?.[0]||'')&&!I.ghg,wid:I.wid?fM(I.wid)+' '+cur():'',reading:o.reading,bank:B.lev+' ('+B.n+' of '+B.L.length+' signals)',secs:cnSections(p,m,kind),n:S.projects.length,
  lab:typeof labHtml==='function'?labHtml(p,m):'',stress:typeof stressRows==='function'?(stressRows(p,m)||{}).rows||[]:[],Y:m.Y.slice(0,Math.min(30,I.life)+1).map(r=>[r.y,r.F]),
  score:(()=>{const st=scoreTot(p,m),s=p.scores||[];return {t:st.t,max:SCMAX,miss:st.miss,rows:SCRIT.map(c=>[c[1],c[0]===1?st.fv:(has(s[c[0]])?num(s[c[0]]):null),c[2]])}})(),
  rank:S.projects.map(q=>{const mq=model(q),st=scoreTot(q,mq);return {title:q.title,t:st.t,miss:st.miss,npv:fM(mq.o.npv),capex:fM(mq.I.capex),ghg:mq.I.ghg?f0(mq.I.ghg):'',reading:mq.o.reading,me:q===p}}).sort((a,b)=>b.t-a.t)}};
` + tail.slice(closeIdx);
const stub = () => { const f = function () { return P }; const P = new Proxy(f, { get: (t, k) => k === Symbol.toPrimitive ? () => '' : k === 'then' ? undefined : k === 'length' ? 0 : P, set: () => true, apply: () => P, construct: () => P, has: () => true }); return P };
const S0 = stub();
const ctx = { console, Math, JSON, Date, Object, Array, String, Number, Set, Map, Promise, RegExp, Error, parseFloat, parseInt, isFinite, isNaN, Intl, Symbol, Proxy, Reflect,
  setTimeout: () => 0, clearTimeout: () => 0, setInterval: () => 0, document: S0,
  window: { claude: undefined, addEventListener() {}, matchMedia: () => ({ matches: false, addEventListener() {} }), innerWidth: 1200, location: { hash: '' } },
  localStorage: { getItem: () => null, setItem() {} }, navigator: { userAgent: '' }, location: { hash: '' },
  MutationObserver: function () { return { observe() {} } }, IntersectionObserver: function () { return { observe() {} } }, ResizeObserver: function () { return { observe() {} } },
  addEventListener() {}, matchMedia: () => ({ matches: false, addEventListener() {} }), history: { replaceState() {} },
  __data: data, __out: {}, __seed: seed, requestAnimationFrame: () => 0, getComputedStyle: () => ({}), CSS: { escape: s => s }, Blob: function () {}, URL: { createObjectURL: () => '' }, fetch: () => Promise.reject() };
ctx.window.document = S0; ctx.self = ctx.window;
vm.createContext(ctx);
vm.runInContext(code, ctx, { filename: 'climb.js' });
const r = ctx.__out.go(pn, kind);
if (!r) { console.error('No project ' + (pn + 1) + ' in this workspace.'); process.exit(1); }
// An adaptation project is valued by the losses it avoids: no emission rows, grid factor or carbon value.
if (r.adapt) for (const sec of r.secs) for (const row of sec[1]) {
  if (/greenhouse gas emissions/i.test(row[0])) { row[1] = 'Not applicable: this is an adaptation project, valued by the losses it avoids' + (r.wid ? ' (' + r.wid + ' a year)' : '') + ', not by emissions.'; row[2] = 0; }
  if (typeof row[1] === 'string') for (const key of ['; grid factor ', '; carbon value ']) {
    const i = row[1].indexOf(key); if (i < 0) continue;
    let d = 0, j = i + 2; for (; j < row[1].length; j++) { const c = row[1][j]; if (c === '(') d++; else if (c === ')') d--; else if (c === ';' && d <= 0) break; }
    row[1] = row[1].slice(0, i) + row[1].slice(j);
  }
}
const esc = s => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const title = kind === 'pin' ? 'Project information note (PIN)' : 'Concept note';
const date = new Date().toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' });
const FONT = "'Aptos Display',Aptos,Calibri,Arial,sans-serif";
let todo = 0;
const rows = r.secs.map(([h, list]) => `<h2>${esc(h)}</h2><table class="t" width="100%">${list.map(([l, v, f]) => { if (f === 1) todo++;
  return `<tr><th>${esc(l)}</th><td class="${f === 1 ? 'todo' : f === 2 ? 'auto' : ''}">${esc(v)}${f === 2 ? ' <span class="src">(from the screening)</span>' : ''}</td></tr>`; }).join('')}</table>`).join('\n');

// Charts drawn with table cells, so they show in Word without pictures or add-ins.
const fmt = v => { const a = Math.abs(v); return (v < 0 ? '−' : '') + (a >= 1e9 ? (a / 1e9).toFixed(1) + ' bn' : a >= 1e6 ? (a / 1e6).toFixed(1) + ' m' : a >= 1e3 ? (a / 1e3).toFixed(0) + 'k' : a.toFixed(0)); };
function cashChart(Y) {
  const H = 5, mx = Math.max(1, ...Y.map(y => Math.abs(y[1]))), lev = v => v === 0 ? 0 : Math.max(1, Math.round(Math.abs(v) / mx * H));
  const w = (100 / Y.length).toFixed(2), cell = (c, top) => `<td width="${w}%" style="width:${w}%;height:7pt;padding:0;border-left:1pt solid #fff;${top ? 'border-top:1.5pt solid #5f5e5a;' : ''}font-size:2pt;line-height:7pt;mso-line-height-rule:exactly${c ? ';background:' + c : ''}">&nbsp;</td>`;
  const up = Y.some(y => y[1] > 0) ? H : 0, dn = Y.some(y => y[1] < 0) ? H : 0;
  let out = '';
  for (let k = up; k >= 1; k--) out += '<tr>' + Y.map(([, v]) => cell(v > 0 && lev(v) >= k ? '#176b42' : '')).join('') + '</tr>';
  for (let k = 1; k <= dn; k++) out += '<tr>' + Y.map(([, v]) => cell(v < 0 && lev(v) >= k ? '#b3261e' : '', k === 1)).join('') + '</tr>';
  out += '<tr>' + Y.map(([y]) => `<td width="${w}%" style="padding:0;${dn ? '' : 'border-top:1.5pt solid #5f5e5a;'}font-size:7pt;color:#5f5e5a;text-align:center">${y % 5 === 0 ? y : ''}</td>`).join('') + '</tr>';
  const lo = Math.min(...Y.map(y => y[1])), hi = Math.max(...Y.map(y => y[1]));
  return `<table class="chart" width="100%" cellspacing="0" cellpadding="0" style="width:100%;table-layout:fixed;border-collapse:collapse">${out}</table><p class="note">Net cash flow by year (year 0 to ${Y[Y.length - 1][0]}). Green: money in. Red: money out. Highest ${fmt(hi)}, lowest ${fmt(lo)} ${esc(r.cur)}.</p>`;
}
function stack(segs) {
  const tot = segs.reduce((a, s) => a + s.w, 0) || 100;
  return `<table width="100%" cellspacing="0" cellpadding="0" style="width:100%;table-layout:fixed;border-collapse:collapse;margin:3pt 0"><tr>${segs.filter(s => s.w > 0).map(s => `<td width="${(s.w / tot * 100).toFixed(1)}%" style="width:${(s.w / tot * 100).toFixed(1)}%;height:12pt;padding:1pt 3pt;background:${s.c};color:#fff;font-size:7.5pt;border-right:1pt solid #fff">${s.w / tot >= 0.12 ? esc(s.t) : '&nbsp;'}</td>`).join('')}</tr></table>`;
}
// The online tool's Finance lab, stress test and capital stack, turned into Word-friendly HTML.
function wordify(h) {
  if (!h) return '';
  h = h.replace(/<div class="cfb"[^>]*>[\s\S]*?<\/div>/g, '<p class="note">The cash flow chart is near the top of this note.</p>').replace(/<p class="note">Green: money in\.[^<]*<\/p>/g, '');
  h = h.replace(/<div class="stk">([\s\S]*?)<\/div>/g, (_, inner) => stack([...inner.matchAll(/<i style="width:([\d.]+)%;background:(#[0-9a-f]+)"(?: title="([^"]*)")?><\/i>/g)].map(x => ({ w: +x[1], c: x[2], t: x[3] || '' }))));
  h = h.replace(/<details[^>]*>\s*<summary>([\s\S]*?)<\/summary>/g, '<h2>$1</h2>').replace(/<\/details>/g, '');
  h = h.replace(/<dl[^>]*>/g, '<table class="t" width="100%">').replace(/<\/dl>/g, '</table>').replace(/<dt>/g, '<tr><th>').replace(/<\/dt>/g, '</th>').replace(/<dd>/g, '<td>').replace(/<\/dd>/g, '</td></tr>');
  h = h.replace(/<div class="scroll">/g, '<div>').replace(/class="stack"/g, 'class="t g"').replace(/<button[\s\S]*?<\/button>/g, '').replace(/ (role|aria-label|data-[a-z]+)="[^"]*"/g, '');
  return h;
}
const sc = r.score;
const scoreHtml = `<h2>Screening score and ranking</h2><p>Score: <b>${sc.t} of ${sc.max}</b>${sc.miss ? ` (${sc.miss} of the ${sc.rows.length} criteria are still to be scored, so the total will rise once they are)` : ''}. Each criterion is scored 1 (low) to 3 (high) and counts equally. Financial viability is worked out from the results.</p>
<table class="t g" width="100%"><tr><th>Criterion</th><th style="width:12%">Score</th><th>What it measures</th></tr>${sc.rows.map(([n, v, d]) => `<tr><td>${esc(n)}</td><td class="${v === null ? 'todo' : ''}">${v === null ? 'To score' : v + ' of 3'}</td><td>${esc(d)}</td></tr>`).join('')}</table>
${r.rank.length > 1 ? `<p><b>Ranking among the ${r.rank.length} projects in this workspace</b></p><table class="t g" width="100%"><tr><th style="width:6%">Rank</th><th>Project</th><th>Score</th><th>NPV (${esc(r.cur)})</th><th>Result</th></tr>${r.rank.map((q, k) => `<tr${q.me ? ' style="font-weight:bold;background:#fff8d6"' : ''}><td>${k + 1}</td><td>${esc(q.title)}</td><td>${q.t} of ${sc.max}</td><td>${esc(q.npv)}</td><td>${esc(q.reading)}</td></tr>`).join('')}</table>` : '<p class="note">Add more projects to the workspace to rank them against each other.</p>'}`;
const extra = kind === 'pin' ? '' : wordify(r.lab) + scoreHtml;
const doc = `<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word"><head><meta charset="utf-8"><title>${esc(r.title)}</title>
<style>body,p,td,th,li,div,span,h1,h2,h3{font-family:${FONT}}body{font-size:10.5pt;color:#17231c}h1{font-size:18pt;margin:0}h2{font-size:12.5pt;color:#176b42;border-bottom:1.5pt solid #f1d600;margin:16pt 0 4pt}
.band{background:#176b42;color:#fff;padding:10pt}.band .k{color:#f1d600;font-size:8pt;font-weight:bold}.band .s{color:#d9d7cf;font-size:9pt}table{border-collapse:collapse;width:100%}
.t th{width:30%;text-align:left;vertical-align:top;padding:4pt;border:0.5pt solid #d9d7cf;background:#f4f3ee;font-weight:bold}.t td{vertical-align:top;padding:4pt;border:0.5pt solid #d9d7cf}
.g th{width:auto}.t td.n,.t th.n{text-align:right}.bad{color:#b3261e;font-weight:bold}
.todo{color:#8a6d00;background:#fff8d6}.src{color:#5f5e5a;font-size:8.5pt}.f td{border:0.5pt solid #d9d7cf;padding:5pt;width:33%}.f b{font-size:12pt}.note{color:#5f5e5a;font-size:8.5pt}</style></head><body>
<div class="band"><div class="k">${esc(title.toUpperCase())}${r.place ? ' · ' + esc(r.place) : ''}</div><h1>${esc(r.title)}</h1><div class="s">${esc(r.band)}</div></div>
<table class="f"><tr>${r.facts.slice(0, 3).map(([l, v]) => `<td>${esc(l)}<br><b>${esc(v)}</b></td>`).join('')}</tr><tr>${r.facts.slice(3).map(([l, v]) => `<td>${esc(l)}<br><b>${esc(v)}</b></td>`).join('')}</tr></table>
<p><b>Screening result: ${esc(r.reading)}</b> · Bankability: ${esc(r.bank)}</p>
${kind === 'pin' ? '' : '<h2>Cash flow over the project life</h2>' + cashChart(r.Y)}
${rows}
${extra}
<p class="note">Prepared with CLIMB (Climate Investment Modelling and Bankability) on ${esc(date)}. Rows marked "To complete" need the city's input; rows marked "from the screening" are worked out by CLIMB. Screening-level figures for early discussion only: not a detailed project report, a full appraisal or a funding offer.</p>
</body></html>`;
fs.writeFileSync(outPath, doc.replace(/\b([Aa]) (adaptation|integrated|urban|energy|electric|efficient|open|EV)\b/g, "$1n $2"));
// plain text for the chat
console.log(`${title}: ${r.title}${r.place ? ' (' + r.place + ')' : ''}`);
console.log(r.facts.map(([l, v]) => `${l}: ${v}`).join(' | '));
console.log(`Screening result: ${r.reading}. Bankability: ${r.bank}`);
for (const [h, list] of r.secs) { console.log('\n' + h); for (const [l, v] of list) console.log(`- ${l}: ${v}`); }
if (kind !== 'pin' && r.stress.length) { console.log('\nStress test (whole model rerun): case | NPV | IRR | lowest DSCR | result'); r.stress.forEach(x => console.log('- ' + x.join(' | '))); }
if (kind !== 'pin') { console.log(`\nScreening score: ${sc.t} of ${sc.max}` + (sc.miss ? ` (${sc.miss} criteria still to score)` : ''));
  for (const [n, v] of sc.rows) console.log(`- ${n}: ${v === null ? 'to score' : v + ' of 3'}`);
  if (r.rank.length > 1) { console.log('Ranking:'); r.rank.forEach((q, k) => console.log(`${k + 1}. ${q.title}: ${q.t} of ${sc.max}, NPV ${q.npv}, ${q.reading}`)); } }
console.log(`\nSaved ${outPath} (opens in Word). ${todo} row(s) say "To complete".`);
